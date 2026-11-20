package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// fakeUpstream stands in for the Python API and counts what reaches it.
type fakeUpstream struct {
	srv      *httptest.Server
	messages atomic.Int64
	next     atomic.Int64
}

func newFake(t *testing.T) *fakeUpstream {
	f := &fakeUpstream{}
	f.srv = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		switch {
		case r.Method == http.MethodPost && r.URL.Path == "/sessions":
			var in struct{ Mode string }
			json.NewDecoder(r.Body).Decode(&in) // the fake echoes the mode so tests see what reached it
			fmt.Fprintf(w, `{"session_id": "s%d", "mode": %q}`, f.next.Add(1), in.Mode)
		case r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/messages"):
			if r.Header.Get("Authorization") != "" {
				t.Errorf("the session token leaked upstream")
			}
			f.messages.Add(1)
			w.Header().Set("Content-Type", "text/event-stream")
			io.WriteString(w, "data: {\"type\": \"reply\", \"text\": \"hi\"}\n\n")
			w.(http.Flusher).Flush()
			io.WriteString(w, "data: {\"type\": \"done\"}\n\n")
		default:
			http.NotFound(w, r)
		}
	}))
	t.Cleanup(f.srv.Close)
	return f
}

type clock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *clock) now() time.Time      { c.mu.Lock(); defer c.mu.Unlock(); return c.t }
func (c *clock) add(d time.Duration) { c.mu.Lock(); c.t = c.t.Add(d); c.mu.Unlock() }
func newClock(s string) *clock       { t, _ := time.Parse(time.RFC3339, s); return &clock{t: t} }
func setup(t *testing.T, capN int) (*Gateway, *fakeUpstream, *clock) {
	f := newFake(t)
	c := newClock("2026-11-21T10:00:00Z")
	g, err := New(f.srv.URL, capN, c.now)
	if err != nil {
		t.Fatal(err)
	}
	return g, f, c
}

func do(g http.Handler, method, path, token, body string) *httptest.ResponseRecorder {
	req := httptest.NewRequest(method, path, strings.NewReader(body))
	req.RemoteAddr = "203.0.113.7:5555"
	if token != "" {
		req.Header.Set("Authorization", "Bearer "+token)
	}
	rec := httptest.NewRecorder()
	g.ServeHTTP(rec, req)
	return rec
}

func session(t *testing.T, g http.Handler) (string, string) {
	rec := do(g, http.MethodPost, "/sessions", "", "")
	if rec.Code != http.StatusOK {
		t.Fatalf("create session: %d %s", rec.Code, rec.Body)
	}
	var s struct {
		ID    string `json:"session_id"`
		Token string `json:"token"`
	}
	if err := json.Unmarshal(rec.Body.Bytes(), &s); err != nil || s.ID == "" || s.Token == "" {
		t.Fatalf("no id or token in %s", rec.Body)
	}
	return s.ID, s.Token
}

func TestValidFlowStreamsTheReply(t *testing.T) {
	g, f, _ := setup(t, 10)
	id, tok := session(t, g)
	rec := do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "my card was stolen"}`)
	if rec.Code != http.StatusOK || !strings.Contains(rec.Body.String(), `"type": "done"`) || f.messages.Load() != 1 {
		t.Fatalf("got %d %q, upstream saw %d", rec.Code, rec.Body, f.messages.Load())
	}
	if do(g, http.MethodGet, "/healthz", "", "").Code != http.StatusOK {
		t.Fatal("healthz")
	}
}

func TestTokenIsRequired(t *testing.T) {
	g, f, _ := setup(t, 10)
	id, tok := session(t, g)
	other, _ := session(t, g)
	for _, tc := range []struct{ name, path, token string }{
		{"missing", "/sessions/" + id + "/messages", ""},
		{"wrong", "/sessions/" + id + "/messages", "not-the-token"},
		{"another session's token", "/sessions/" + other + "/messages", tok},
		{"trace without token", "/sessions/" + id + "/trace", ""},
	} {
		t.Run(tc.name, func(t *testing.T) {
			if rec := do(g, methodFor(tc.path), tc.path, tc.token, `{"text": "x"}`); rec.Code != http.StatusUnauthorized {
				t.Fatalf("got %d", rec.Code)
			}
		})
	}
	if f.messages.Load() != 0 {
		t.Fatal("an unauthorised message reached upstream")
	}
}

func methodFor(path string) string {
	if strings.HasSuffix(path, "/messages") {
		return http.MethodPost
	}
	return http.MethodGet
}

func TestRateLimitPerIPAndWindow(t *testing.T) {
	g, f, c := setup(t, 10)
	id, tok := session(t, g)
	for i := 1; i <= 20; i++ {
		if rec := do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`); rec.Code != http.StatusOK {
			t.Fatalf("message %d: %d", i, rec.Code)
		}
	}
	rec := do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`)
	if rec.Code != http.StatusTooManyRequests || rec.Header().Get("Retry-After") == "" {
		t.Fatalf("21st message: %d, Retry-After %q", rec.Code, rec.Header().Get("Retry-After"))
	}
	c.add(10*time.Minute + time.Second)
	if rec := do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`); rec.Code != http.StatusOK {
		t.Fatalf("after the window: %d", rec.Code)
	}
	if f.messages.Load() != 21 {
		t.Fatalf("upstream saw %d messages, want 21", f.messages.Load())
	}
}

func TestDailyCapResetsAtUTCMidnight(t *testing.T) {
	g, _, c := setup(t, 2)
	session(t, g)
	session(t, g)
	rec := do(g, http.MethodPost, "/sessions", "", "")
	if rec.Code != http.StatusServiceUnavailable || !strings.Contains(rec.Body.String(), "closed for today") {
		t.Fatalf("over the cap: %d %q", rec.Code, rec.Body)
	}
	c.add(13*time.Hour + time.Minute) // 10:00Z -> 23:01Z, same UTC day
	if do(g, http.MethodPost, "/sessions", "", "").Code != http.StatusServiceUnavailable {
		t.Fatal("cap reset before UTC midnight")
	}
	c.add(time.Hour) // next UTC day
	session(t, g)
}

func TestOversizedBodyNeverReachesUpstream(t *testing.T) {
	g, f, _ := setup(t, 10)
	id, tok := session(t, g)
	rec := do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "`+strings.Repeat("a", 5000)+`"}`)
	if rec.Code != http.StatusRequestEntityTooLarge || f.messages.Load() != 0 {
		t.Fatalf("got %d, upstream saw %d", rec.Code, f.messages.Load())
	}
}

func TestConcurrentRequestsKeepCountersExact(t *testing.T) {
	g, f, _ := setup(t, 1000)
	id, tok := session(t, g)
	var wg sync.WaitGroup
	var ok, limited atomic.Int64
	for i := 0; i < 60; i++ {
		wg.Add(2)
		go func() {
			defer wg.Done()
			switch do(g, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`).Code {
			case http.StatusOK:
				ok.Add(1)
			case http.StatusTooManyRequests:
				limited.Add(1)
			}
		}()
		go func() { defer wg.Done(); do(g, http.MethodPost, "/sessions", "", "") }()
	}
	wg.Wait()
	if ok.Load() != 20 || limited.Load() != 40 || f.messages.Load() != 20 {
		t.Fatalf("ok %d limited %d upstream %d; want 20, 40, 20", ok.Load(), limited.Load(), f.messages.Load())
	}
	if g.sessionsOn != 61 {
		t.Fatalf("session counter %d, want 61", g.sessionsOn)
	}
}

func TestServesThePageAndCannotLeaveTheWebDir(t *testing.T) {
	g, _, _ := setup(t, 10)
	g.webDir = t.TempDir()
	if err := os.WriteFile(filepath.Join(g.webDir, "index.html"), []byte("<p>chat page</p>"), 0o644); err != nil {
		t.Fatal(err)
	}
	for _, p := range []string{"/", "/break"} {
		if rec := do(g, http.MethodGet, p, "", ""); rec.Code != http.StatusOK || !strings.Contains(rec.Body.String(), "chat page") {
			t.Fatalf("%s: %d %q", p, rec.Code, rec.Body)
		}
	}
	for _, p := range []string{"/../../../../etc/passwd", "/%2e%2e/%2e%2e/etc/hosts"} { // traversal: page or 400, never the file
		rec := do(g, http.MethodGet, p, "", "")
		if strings.Contains(rec.Body.String(), "localhost") || strings.Contains(rec.Body.String(), "root:") ||
			(rec.Code != http.StatusOK && rec.Code != http.StatusBadRequest) {
			t.Fatalf("%s: %d %q", p, rec.Code, rec.Body)
		}
	}
}

func TestTokensSurviveARestartWithTheSameSecret(t *testing.T) {
	g, f, _ := setup(t, 10)
	g.secret = []byte("shared-test-secret")
	id, tok := session(t, g)
	g2, err := New(f.srv.URL, 10, time.Now) // a restarted gateway: nothing carried over in memory
	if err != nil {
		t.Fatal(err)
	}
	if rec := do(g2, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`); rec.Code != http.StatusUnauthorized {
		t.Fatalf("a different secret accepted the token: %d", rec.Code)
	}
	g2.secret = []byte("shared-test-secret")
	if rec := do(g2, http.MethodPost, "/sessions/"+id+"/messages", tok, `{"text": "x"}`); rec.Code != http.StatusOK {
		t.Fatalf("same secret after restart: %d", rec.Code)
	}
}

func TestCreateSessionForwardsTheMode(t *testing.T) {
	g, _, _ := setup(t, 10)
	rec := do(g, http.MethodPost, "/sessions", "", `{"mode": "attacker"}`)
	if rec.Code != http.StatusOK || !strings.Contains(rec.Body.String(), `"mode":"attacker"`) {
		t.Fatalf("mode lost on the way upstream: %d %s", rec.Code, rec.Body)
	}
}

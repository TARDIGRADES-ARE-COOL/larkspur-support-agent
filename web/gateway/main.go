// Demo gateway for the Larkspur Bank agent (docs/SPEC.md section 6). Standard library only.
//
// It sits in front of the Python API and protects a public demo: per-session bearer tokens, a per-IP
// message rate limit, a daily cap on new sessions, a body size limit, and streaming pass-through.
package main

import (
	"bytes"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"strconv"
	"strings"
	"sync"
	"time"
)

const (
	maxBody     = 4 << 10 // 4 KB
	msgLimit    = 20
	msgWindow   = 10 * time.Minute
	defaultCap  = 200
	closedToday = "The demo is closed for today. It reopens at 00:00 UTC.\n"
)

type Gateway struct {
	upstream   *url.URL
	proxy      *httputil.ReverseProxy
	client     *http.Client
	now        func() time.Time
	dailyCap   int
	webDir     string // built chat page to serve at /; empty = API only
	ipHeader   string // trusted header holding the client IP when behind a proxy; empty = use RemoteAddr
	mu         sync.Mutex
	secret     []byte                 // signs session tokens; set GATEWAY_SECRET so tokens survive a restart
	hits       map[string][]time.Time // client IP -> message times inside the window
	day        string                 // UTC date the session count belongs to
	sessionsOn int
}

func New(upstream string, dailyCap int, now func() time.Time) (*Gateway, error) {
	u, err := url.Parse(upstream)
	if err != nil {
		return nil, err
	}
	p := httputil.NewSingleHostReverseProxy(u)
	p.FlushInterval = -1 // flush every write: server-sent events must not be buffered
	return &Gateway{upstream: u, proxy: p, client: &http.Client{Timeout: 30 * time.Second}, now: now,
		dailyCap: dailyCap, secret: randomBytes(32), hits: map[string][]time.Time{}}, nil
}

func (g *Gateway) clientIP(r *http.Request) string {
	if g.ipHeader != "" {
		if v := r.Header.Get(g.ipHeader); v != "" {
			return strings.TrimSpace(strings.Split(v, ",")[0])
		}
	}
	host, _, err := net.SplitHostPort(r.RemoteAddr)
	if err != nil {
		return r.RemoteAddr
	}
	return host
}

// allowMessage records a message for ip and reports whether it is inside the limit; if not, how long to wait.
func (g *Gateway) allowMessage(ip string) (bool, time.Duration) {
	g.mu.Lock()
	defer g.mu.Unlock()
	now := g.now()
	kept := g.hits[ip][:0]
	for _, t := range g.hits[ip] {
		if now.Sub(t) < msgWindow {
			kept = append(kept, t)
		}
	}
	if len(kept) >= msgLimit {
		g.hits[ip] = kept
		return false, msgWindow - now.Sub(kept[0])
	}
	g.hits[ip] = append(kept, now)
	return true, 0
}

// takeSession counts a new session against today's cap (UTC), resetting when the day changes.
func (g *Gateway) takeSession() bool {
	g.mu.Lock()
	defer g.mu.Unlock()
	today := g.now().UTC().Format("2006-01-02")
	if today != g.day {
		g.day, g.sessionsOn = today, 0
	}
	if g.sessionsOn >= g.dailyCap {
		return false
	}
	g.sessionsOn++
	return true
}

func randomBytes(n int) []byte {
	b := make([]byte, n)
	if _, err := rand.Read(b); err != nil {
		panic(err) // the OS random source failing is not recoverable
	}
	return b
}

// tokenFor derives a session's token from its id, so the gateway stores no tokens at all.
func (g *Gateway) tokenFor(id string) string {
	m := hmac.New(sha256.New, g.secret)
	m.Write([]byte(id))
	return hex.EncodeToString(m.Sum(nil))
}

func (g *Gateway) createSession(w http.ResponseWriter, r *http.Request) {
	if !g.takeSession() {
		http.Error(w, closedToday, http.StatusServiceUnavailable)
		return
	}
	body, err := io.ReadAll(io.LimitReader(r.Body, maxBody+1))
	if err != nil || len(body) > maxBody {
		http.Error(w, "request too large", http.StatusRequestEntityTooLarge)
		return
	}
	// forward the body: it carries the mode (customer or attacker), which the API validates
	resp, err := g.client.Post(g.upstream.String()+"/sessions", "application/json", bytes.NewReader(body))
	if err != nil {
		http.Error(w, "upstream unavailable", http.StatusBadGateway)
		return
	}
	defer resp.Body.Close()
	var created map[string]any
	if resp.StatusCode != http.StatusOK || json.NewDecoder(resp.Body).Decode(&created) != nil {
		http.Error(w, "upstream error", http.StatusBadGateway)
		return
	}
	id, _ := created["session_id"].(string)
	if id == "" {
		http.Error(w, "upstream error", http.StatusBadGateway)
		return
	}
	created["token"] = g.tokenFor(id)
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(created)
}

func (g *Gateway) authorised(r *http.Request, id string) bool {
	got := strings.TrimPrefix(r.Header.Get("Authorization"), "Bearer ")
	return got != "" && hmac.Equal([]byte(got), []byte(g.tokenFor(id)))
}

func (g *Gateway) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	switch {
	case r.URL.Path == "/healthz":
		w.Header().Set("Content-Type", "application/json")
		io.WriteString(w, `{"ok": true}`)
	case r.URL.Path == "/stats" && r.Method == http.MethodGet:
		g.proxy.ServeHTTP(w, r) // public counters for the "break my agent" page; no session data
	case r.URL.Path == "/sessions" && r.Method == http.MethodPost:
		g.createSession(w, r)
	case strings.HasPrefix(r.URL.Path, "/sessions/"):
		parts := strings.Split(strings.TrimPrefix(r.URL.Path, "/sessions/"), "/")
		if len(parts) != 2 || parts[0] == "" {
			http.NotFound(w, r)
			return
		}
		if !g.authorised(r, parts[0]) {
			http.Error(w, "missing or wrong session token", http.StatusUnauthorized)
			return
		}
		if parts[1] == "messages" && r.Method == http.MethodPost {
			body, err := io.ReadAll(io.LimitReader(r.Body, maxBody+1))
			if err != nil || len(body) > maxBody {
				http.Error(w, "message too large", http.StatusRequestEntityTooLarge)
				return
			}
			if ok, wait := g.allowMessage(g.clientIP(r)); !ok {
				w.Header().Set("Retry-After", strconv.Itoa(int(wait.Seconds())+1))
				http.Error(w, "too many messages; try again later", http.StatusTooManyRequests)
				return
			}
			r.Body, r.ContentLength = io.NopCloser(bytes.NewReader(body)), int64(len(body))
		}
		r.Header.Del("Authorization") // the token is the gateway's; the API never sees it
		g.proxy.ServeHTTP(w, r)
	case r.Method == http.MethodGet && g.webDir != "":
		g.serveStatic(w, r)
	default:
		http.NotFound(w, r)
	}
}

// serveStatic serves the built chat page; unknown paths (like /break) get index.html so the page can route.
func (g *Gateway) serveStatic(w http.ResponseWriter, r *http.Request) {
	clean := filepath.Join(g.webDir, filepath.FromSlash(path.Clean("/"+r.URL.Path))) // Clean("/"+p) cannot climb out
	if info, err := os.Stat(clean); err == nil && !info.IsDir() {
		http.ServeFile(w, r, clean)
		return
	}
	http.ServeFile(w, r, filepath.Join(g.webDir, "index.html"))
}

// statusRecorder captures the status for the access log and passes Flush through for streaming.
type statusRecorder struct {
	http.ResponseWriter
	status int
}

func (s *statusRecorder) WriteHeader(code int) { s.status = code; s.ResponseWriter.WriteHeader(code) }
func (s *statusRecorder) Flush() {
	if f, ok := s.ResponseWriter.(http.Flusher); ok {
		f.Flush()
	}
}

// logged writes one line per request: time, method, path, status, duration, client IP. Never bodies or tokens.
func logged(g *Gateway, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := g.now()
		rec := &statusRecorder{ResponseWriter: w, status: http.StatusOK}
		next.ServeHTTP(rec, r)
		log.Printf("%s %s %d %s %s", r.Method, r.URL.Path, rec.status, g.now().Sub(start).Round(time.Millisecond),
			g.clientIP(r))
	})
}

func main() {
	capN := defaultCap
	if v := os.Getenv("DAILY_SESSION_CAP"); v != "" {
		n, err := strconv.Atoi(v)
		if err != nil || n < 0 {
			log.Fatalf("DAILY_SESSION_CAP must be a non-negative integer")
		}
		capN = n
	}
	upstream := os.Getenv("UPSTREAM")
	if upstream == "" {
		upstream = "http://localhost:8000"
	}
	g, err := New(upstream, capN, time.Now)
	if err != nil {
		log.Fatal(err)
	}
	if s := os.Getenv("GATEWAY_SECRET"); s != "" {
		g.secret = []byte(s)
	}
	g.webDir = os.Getenv("WEB_DIR")
	g.ipHeader = os.Getenv("CLIENT_IP_HEADER") // e.g. Fly-Client-IP when deployed behind a proxy
	addr := os.Getenv("ADDR")
	if addr == "" {
		addr = ":8080"
	}
	log.SetFlags(log.LstdFlags | log.LUTC)
	log.Printf("gateway on %s -> %s, daily session cap %d", addr, upstream, capN)
	log.Fatal(http.ListenAndServe(addr, logged(g, g)))
}

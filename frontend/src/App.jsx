import { useState, useEffect, useRef } from "react";

const API = "http://localhost:8000";

const TYPE_COLOR = {
  assignment: { bg: "#EEF2FF", text: "#4338CA", dot: "#6366F1" },
  exam:       { bg: "#FEF2F2", text: "#B91C1C", dot: "#EF4444" },
  quiz:       { bg: "#FFFBEB", text: "#92400E", dot: "#F59E0B" },
};

function Badge({ type }) {
  const c = TYPE_COLOR[type] || { bg: "#F3F4F6", text: "#374151", dot: "#9CA3AF" };
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: 5,
      padding: "2px 10px", borderRadius: 999, fontSize: 12, fontWeight: 600,
      background: c.bg, color: c.text,
    }}>
      <span style={{ width: 6, height: 6, borderRadius: "50%", background: c.dot }} />
      {type}
    </span>
  );
}

function DaysUntil({ dateStr }) {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const due = new Date(dateStr);
  const diff = Math.ceil((due - today) / 86400000);
  if (diff < 0) return <span style={{ color: "#9CA3AF", fontSize: 12 }}>Past</span>;
  if (diff === 0) return <span style={{ color: "#EF4444", fontSize: 12, fontWeight: 700 }}>Today</span>;
  if (diff <= 3) return <span style={{ color: "#F59E0B", fontSize: 12, fontWeight: 600 }}>{diff}d left</span>;
  return <span style={{ color: "#6B7280", fontSize: 12 }}>{diff}d left</span>;
}

function UploadZone({ onResult, onError, loading, setLoading }) {
  const [dragging, setDragging] = useState(false);
  const inputRef = useRef();

  const handleFile = async (file) => {
    if (!file || !file.name.endsWith(".pdf")) {
      onError("Please upload a PDF file.");
      return;
    }
    setLoading(true);
    onError(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const res = await fetch(`${API}/api/syllabus/upload`, { method: "POST", body: form });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      onResult(data);
    } catch (e) {
      onError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      onClick={() => !loading && inputRef.current.click()}
      onDragOver={e => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={e => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]); }}
      style={{
        border: `2px dashed ${dragging ? "#6366F1" : "#D1D5DB"}`,
        borderRadius: 16, padding: "48px 32px", textAlign: "center",
        cursor: loading ? "not-allowed" : "pointer",
        background: dragging ? "#EEF2FF" : "#FAFAFA",
        transition: "all 0.2s",
      }}
    >
      <input ref={inputRef} type="file" accept=".pdf" style={{ display: "none" }}
        onChange={e => handleFile(e.target.files[0])} />
      <div style={{ fontSize: 40, marginBottom: 12 }}>
        {loading ? "⏳" : "📄"}
      </div>
      <p style={{ fontWeight: 700, fontSize: 16, color: "#111827", margin: "0 0 4px" }}>
        {loading ? "Parsing syllabus…" : "Drop your syllabus PDF here"}
      </p>
      <p style={{ fontSize: 13, color: "#6B7280", margin: 0 }}>
        {loading ? "This may take 20–40 seconds depending on PDF length"
                 : "or click to browse — PDF only"}
      </p>
    </div>
  );
}

function ResultCard({ result }) {
  const sorted = [...result.deadlines].sort((a, b) => new Date(a.date) - new Date(b.date));
  return (
    <div style={{ background: "#fff", borderRadius: 16, border: "1px solid #E5E7EB", overflow: "hidden" }}>
      {/* Header */}
      <div style={{ padding: "20px 24px", borderBottom: "1px solid #F3F4F6", display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <p style={{ margin: "0 0 2px", fontSize: 12, fontWeight: 600, color: "#6366F1", textTransform: "uppercase", letterSpacing: 1 }}>
            Parsed Successfully
          </p>
          <h2 style={{ margin: "0 0 4px", fontSize: 22, fontWeight: 800, color: "#111827" }}>
            {result.subject_name}
          </h2>
          <div style={{ display: "flex", gap: 12, fontSize: 13, color: "#6B7280" }}>
            {result.subject_code && <span>Code: <strong>{result.subject_code}</strong></span>}
            {result.credits && <span>Credits: <strong>{result.credits}</strong></span>}
          </div>
        </div>
        <div style={{ textAlign: "right" }}>
          <p style={{ margin: 0, fontSize: 28, fontWeight: 800, color: "#111827" }}>{result.deadlines_saved}</p>
          <p style={{ margin: 0, fontSize: 12, color: "#6B7280" }}>deadlines found</p>
        </div>
      </div>

      {/* Deadlines list */}
      <div style={{ padding: "8px 0" }}>
        {sorted.length === 0 ? (
          <p style={{ textAlign: "center", color: "#9CA3AF", padding: 24 }}>No deadlines extracted</p>
        ) : sorted.map((d, i) => (
          <div key={i} style={{
            display: "flex", alignItems: "center", gap: 16,
            padding: "12px 24px",
            borderBottom: i < sorted.length - 1 ? "1px solid #F9FAFB" : "none",
          }}>
            <div style={{ minWidth: 80, fontSize: 13, fontWeight: 600, color: "#374151" }}>
              {new Date(d.date).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
            </div>
            <div style={{ flex: 1, fontSize: 14, color: "#111827" }}>{d.title}</div>
            <Badge type={d.type} />
            <DaysUntil dateStr={d.date} />
          </div>
        ))}
      </div>
    </div>
  );
}

function SubjectsList({ refresh }) {
  const [subjects, setSubjects] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch(`${API}/api/subjects`)
      .then(r => r.json())
      .then(setSubjects)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [refresh]);

  if (loading) return <p style={{ color: "#9CA3AF", fontSize: 13 }}>Loading subjects…</p>;
  if (!subjects.length) return (
    <p style={{ color: "#9CA3AF", fontSize: 13 }}>No subjects yet — upload a syllabus to get started.</p>
  );

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {subjects.map(s => (
        <div key={s.id} style={{
          background: "#fff", border: "1px solid #E5E7EB", borderRadius: 10,
          padding: "12px 16px", display: "flex", justifyContent: "space-between", alignItems: "center"
        }}>
          <div>
            <p style={{ margin: 0, fontWeight: 700, fontSize: 14, color: "#111827" }}>{s.name}</p>
            <p style={{ margin: 0, fontSize: 12, color: "#9CA3AF" }}>
              {s.code || "No code"} · {s.credits ? `${s.credits} credits` : "Credits unknown"}
            </p>
          </div>
          <span style={{ fontSize: 11, color: "#6B7280" }}>
            {new Date(s.created_at).toLocaleDateString()}
          </span>
        </div>
      ))}
    </div>
  );
}

function AllDeadlines({ refresh }) {
  const [deadlines, setDeadlines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("all");

  useEffect(() => {
    fetch(`${API}/api/deadlines`)
      .then(r => r.json())
      .then(setDeadlines)
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [refresh]);

  const filtered = filter === "all" ? deadlines : deadlines.filter(d => d.type === filter);

  if (loading) return <p style={{ color: "#9CA3AF", fontSize: 13 }}>Loading deadlines…</p>;
  if (!deadlines.length) return <p style={{ color: "#9CA3AF", fontSize: 13 }}>No deadlines yet.</p>;

  return (
    <div>
      {/* Filter tabs */}
      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        {["all", "assignment", "exam", "quiz"].map(f => (
          <button key={f} onClick={() => setFilter(f)} style={{
            padding: "4px 14px", borderRadius: 999, fontSize: 12, fontWeight: 600,
            border: "none", cursor: "pointer",
            background: filter === f ? "#6366F1" : "#F3F4F6",
            color: filter === f ? "#fff" : "#374151",
          }}>
            {f === "all" ? "All" : f.charAt(0).toUpperCase() + f.slice(1)}
          </button>
        ))}
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
        {filtered.map(d => (
          <div key={d.id} style={{
            background: "#fff", border: "1px solid #E5E7EB", borderRadius: 10,
            padding: "10px 16px", display: "flex", alignItems: "center", gap: 14
          }}>
            <div style={{ minWidth: 72, fontSize: 12, fontWeight: 700, color: "#374151" }}>
              {new Date(d.deadline_date).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
            </div>
            <div style={{ flex: 1 }}>
              <p style={{ margin: 0, fontSize: 13, fontWeight: 600, color: "#111827" }}>{d.title}</p>
              <p style={{ margin: 0, fontSize: 11, color: "#9CA3AF" }}>{d.subject_name} {d.subject_code ? `(${d.subject_code})` : ""}</p>
            </div>
            <Badge type={d.type} />
            <DaysUntil dateStr={d.deadline_date} />
          </div>
        ))}
      </div>
    </div>
  );
}

function AgentChat() {
  const [messages, setMessages] = useState([
    { role: "agent", content: "Hi! I'm CampusAI, your academic assistant. Ask me anything about your course syllabus, assignments, or exams!" }
  ]);
  const [input, setInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [threadId] = useState(() => "thread_" + Math.random().toString(36).substring(2, 9));
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, chatLoading]);

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || chatLoading) return;

    const userMsg = { role: "user", content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput("");
    setChatLoading(true);

    try {
      const res = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: input, thread_id: threadId })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Chat failed");
      setMessages(prev => [...prev, { role: "agent", content: data.response }]);
    } catch (err) {
      setMessages(prev => [...prev, { role: "agent", content: `❌ Error: ${err.message}` }]);
    } finally {
      setChatLoading(false);
    }
  };

  return (
    <div style={{
      background: "#fff", border: "1px solid #E5E7EB", borderRadius: 16,
      height: "500px", display: "flex", flexDirection: "column", overflow: "hidden"
    }}>
      {/* Chat Header */}
      <div style={{
        padding: "14px 20px", borderBottom: "1px solid #F3F4F6",
        display: "flex", alignItems: "center", gap: 10, background: "#FAFAFA"
      }}>
        <div style={{ fontSize: 24 }}>🤖</div>
        <div>
          <h3 style={{ margin: 0, fontSize: 15, fontWeight: 700, color: "#111827" }}>CampusAI Agent</h3>
          <p style={{ margin: 0, fontSize: 11, color: "#10B981", fontWeight: 600 }}>Active · Session Thread</p>
        </div>
      </div>

      {/* Message List */}
      <div style={{ flex: 1, padding: 20, overflowY: "auto", display: "flex", flexDirection: "column", gap: 12 }}>
        {messages.map((m, i) => {
          const isUser = m.role === "user";
          return (
            <div key={i} style={{
              display: "flex", justifyContent: isUser ? "flex-end" : "flex-start"
            }}>
              <div style={{
                maxWidth: "80%", padding: "10px 16px", borderRadius: 16,
                fontSize: 14, lineHeight: 1.5,
                background: isUser ? "#6366F1" : "#F3F4F6",
                color: isUser ? "#fff" : "#111827",
                borderBottomRightRadius: isUser ? 4 : 16,
                borderBottomLeftRadius: isUser ? 16 : 4,
                whiteSpace: "pre-wrap"
              }}>
                {m.content}
              </div>
            </div>
          );
        })}
        {chatLoading && (
          <div style={{ display: "flex", justifyContent: "flex-start" }}>
            <div style={{
              background: "#F3F4F6", color: "#6B7280", padding: "10px 16px",
              borderRadius: 16, borderBottomLeftRadius: 4, fontSize: 14
            }}>
              Thinking...
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input form */}
      <form onSubmit={handleSend} style={{
        padding: 16, borderTop: "1px solid #F3F4F6", display: "flex", gap: 10
      }}>
        <input
          type="text"
          value={input}
          onChange={e => setInput(e.target.value)}
          placeholder="Ask the agent to check deadlines, plan studies, etc..."
          disabled={chatLoading}
          style={{
            flex: 1, padding: "10px 16px", borderRadius: 10, border: "1px solid #E5E7EB",
            outline: "none", fontSize: 14
          }}
        />
        <button
          type="submit"
          disabled={chatLoading || !input.trim()}
          style={{
            background: "#6366F1", color: "#fff", border: "none", borderRadius: 10,
            padding: "0 20px", fontWeight: 600, fontSize: 14, cursor: "pointer",
            opacity: chatLoading || !input.trim() ? 0.6 : 1
          }}
        >
          Send
        </button>
      </form>
    </div>
  );
}

// ── Main App ──────────────────────────────────────────────────────────────────
export default function App() {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState("upload");
  const [refresh, setRefresh] = useState(0);

  const handleResult = (data) => {
    setResult(data);
    setRefresh(r => r + 1);
    setTab("upload");
  };

  const tabs = [
    { key: "upload", label: "Upload Syllabus" },
    { key: "subjects", label: "Subjects" },
    { key: "deadlines", label: "All Deadlines" },
    { key: "chat", label: "Chat Agent" },
  ];

  return (
    <div style={{ minHeight: "100vh", background: "#F9FAFB", fontFamily: "'Inter', system-ui, sans-serif" }}>
      {/* Top bar */}
      <div style={{ background: "#fff", borderBottom: "1px solid #E5E7EB", padding: "0 32px" }}>
        <div style={{ maxWidth: 760, margin: "0 auto", display: "flex", alignItems: "center", justifyContent: "space-between", height: 56 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span style={{ fontSize: 22 }}>🎓</span>
            <span style={{ fontWeight: 800, fontSize: 17, color: "#111827" }}>CampusAI</span>
            <span style={{ fontSize: 11, padding: "2px 8px", background: "#EEF2FF", color: "#6366F1", borderRadius: 999, fontWeight: 600 }}>beta</span>
          </div>
          <div style={{ display: "flex", gap: 4 }}>
            {tabs.map(t => (
              <button key={t.key} onClick={() => setTab(t.key)} style={{
                padding: "6px 14px", borderRadius: 8, border: "none", cursor: "pointer",
                fontSize: 13, fontWeight: 600,
                background: tab === t.key ? "#EEF2FF" : "transparent",
                color: tab === t.key ? "#6366F1" : "#6B7280",
              }}>
                {t.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main content */}
      <div style={{ maxWidth: 760, margin: "0 auto", padding: "32px 16px" }}>

        {tab === "upload" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
            <div>
              <h1 style={{ margin: "0 0 4px", fontSize: 24, fontWeight: 800, color: "#111827" }}>
                Upload a Syllabus
              </h1>
              <p style={{ margin: 0, color: "#6B7280", fontSize: 14 }}>
                Drop any course syllabus PDF — CampusAI will extract subjects and deadlines automatically.
              </p>
            </div>

            <UploadZone
              onResult={handleResult}
              onError={setError}
              loading={loading}
              setLoading={setLoading}
            />

            {error && (
              <div style={{ background: "#FEF2F2", border: "1px solid #FCA5A5", borderRadius: 10, padding: "12px 16px", color: "#B91C1C", fontSize: 13 }}>
                ❌ {error}
              </div>
            )}

            {result && <ResultCard result={result} />}
          </div>
        )}

        {tab === "subjects" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div>
              <h1 style={{ margin: "0 0 4px", fontSize: 24, fontWeight: 800, color: "#111827" }}>Subjects</h1>
              <p style={{ margin: 0, color: "#6B7280", fontSize: 14 }}>All subjects parsed from uploaded syllabi.</p>
            </div>
            <SubjectsList refresh={refresh} />
          </div>
        )}

        {tab === "deadlines" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div>
              <h1 style={{ margin: "0 0 4px", fontSize: 24, fontWeight: 800, color: "#111827" }}>All Deadlines</h1>
              <p style={{ margin: 0, color: "#6B7280", fontSize: 14 }}>Every assignment, exam, and quiz across all your subjects.</p>
            </div>
            <AllDeadlines refresh={refresh} />
          </div>
        )}

        {tab === "chat" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div>
              <h1 style={{ margin: "0 0 4px", fontSize: 24, fontWeight: 800, color: "#111827" }}>Chat Agent</h1>
              <p style={{ margin: 0, color: "#6B7280", fontSize: 14 }}>Interact with the LangGraph agent loaded with your syllabus parser tool.</p>
            </div>
            <AgentChat />
          </div>
        )}
      </div>
    </div>
  );
}

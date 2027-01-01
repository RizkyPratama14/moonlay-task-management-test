"use client";

import { useEffect, useRef, useState } from "react";
import { chatbotApi } from "@/lib/api";

const SAMPLE_PROMPTS = [
  "Tampilkan semua task yang statusnya belum selesai.",
  "Berapa jumlah task yang sudah selesai?",
  "Tugas apa saja yang deadlinenya hari ini?",
  "Siapa assignee dari task Perbaikan AC Ruang Meeting Lantai 3?",
];

export default function ChatbotPanel() {
  const [messages, setMessages] = useState([
    {
      role: "bot",
      text: "Halo! Saya AI Task Assistant. Tanyakan apa saja tentang status, jumlah selesai, deadline, atau assignee task di PostgreSQL.",
      provider: "",
      matchedTasks: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendQuestion(questionText) {
    const trimmed = questionText.trim();
    if (!trimmed || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", text: trimmed, matchedTasks: [] },
    ]);
    setInput("");
    setLoading(true);

    try {
      const res = await chatbotApi.query(trimmed);
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: res.answer,
          provider: res.provider,
          matchedTasks: res.matched_tasks || [],
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: `Maaf, gagal memproses pertanyaan: ${err.message}`,
          provider: "error",
          matchedTasks: [],
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    sendQuestion(input);
  }

  return (
    <aside className="chatbot-card">
      <div className="chatbot-header">
        <div>
          <h2 className="chatbot-title">
            <span className="ai-dot" />
            AI Task Assistant
          </h2>
          <p className="chatbot-subtitle">
            Tanya data task langsung dari PostgreSQL
          </p>
        </div>
      </div>

      <div className="chatbot-prompts">
        {SAMPLE_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            className="prompt-chip"
            onClick={() => sendQuestion(prompt)}
            disabled={loading}
          >
            {prompt}
          </button>
        ))}
      </div>

      <div className="chatbot-messages">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`chat-msg ${
              msg.role === "user" ? "chat-msg-user" : "chat-msg-bot"
            }`}
          >
            <div>{msg.text}</div>

            {msg.matchedTasks && msg.matchedTasks.length > 0 && (
              <div className="chat-matched-list">
                {msg.matchedTasks.slice(0, 4).map((t) => (
                  <div key={t.id} className="chat-matched-item">
                    <span>{t.title}</span>
                    <strong>{t.status}</strong>
                  </div>
                ))}
              </div>
            )}

            {msg.provider && (
              <span className="chat-provider">via {msg.provider}</span>
            )}
          </div>
        ))}
        {loading && (
          <div className="chat-msg chat-msg-bot">Sedang menganalisis data...</div>
        )}
        <div ref={endRef} />
      </div>

      <form className="chatbot-form" onSubmit={handleSubmit}>
        <input
          type="text"
          className="input"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Tanya seputar task..."
          disabled={loading}
        />
        <button
          type="submit"
          className="btn btn-primary"
          disabled={loading || !input.trim()}
        >
          Kirim
        </button>
      </form>
    </aside>
  );
}

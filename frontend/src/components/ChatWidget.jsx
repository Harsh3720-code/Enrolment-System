import { useState } from "react";
import { agent } from "../api";

export default function ChatWidget({ applicationId }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([
    { role: "assistant", text: "Hi! Ask me about programs, requirements, or your application status." },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  async function send() {
    if (!input.trim()) return;
    const userMsg = { role: "user", text: input };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setSending(true);
    try {
      const res = await agent.chat(userMsg.text, applicationId);
      setMessages((m) => [...m, { role: "assistant", text: res.data.reply }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "assistant", text: "Sorry, something went wrong. Please try again." }]);
    } finally {
      setSending(false);
    }
  }

  if (!open) {
    return (
      <button className="chat-fab" onClick={() => setOpen(true)}>
        Ask the assistant
      </button>
    );
  }

  return (
    <div className="chat-widget">
      <div className="chat-header">
        <span>Enrollment Assistant</span>
        <button className="btn btn-ghost" onClick={() => setOpen(false)}>
          ✕
        </button>
      </div>
      <div className="chat-body">
        {messages.map((m, i) => (
          <div key={i} className={`chat-msg chat-${m.role}`}>
            {m.text}
          </div>
        ))}
        {sending && <div className="chat-msg chat-assistant">Thinking...</div>}
      </div>
      <div className="chat-input-row">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
          placeholder="Type a question..."
        />
        <button className="btn btn-primary" onClick={send} disabled={sending}>
          Send
        </button>
      </div>
    </div>
  );
}

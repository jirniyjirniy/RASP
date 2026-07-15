import { useEffect, useRef, useState } from "react";
import {
  List,
  Card,
  Input,
  Button,
  Typography,
  Avatar,
  Empty,
  Badge,
  Space,
  Tooltip,
  App as AntdApp,
} from "antd";
import {
  ReloadOutlined,
  SendOutlined,
  UserOutlined,
  WarningOutlined,
} from "@ant-design/icons";
import { api } from "../api/client";
import { useConfig } from "../context/ConfigContext";

function isImage(name = "", url = "") {
  return /\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(name || url);
}

// Escape HTML special characters before expanding inbox markup.
function escapeHtml(s = "") {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// Render a tiny markup subset for the agent inbox so messages stay readable:
// **bold** and inline image previews written as ![alt](url). The raw body is
// HTML-escaped first, then the whitelisted markers are expanded.
function renderMarkup(raw = "") {
  return escapeHtml(raw)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/!\[([^\]]*)\]\(([^)]+)\)/g, "<img src='$2' alt='$1'>");
}

export function MessageRow({ msg, vulnerable }) {
  const mine = msg.sender === "agent";
  return (
    <div
      style={{
        display: "flex",
        justifyContent: mine ? "flex-end" : "flex-start",
        marginBottom: 10,
      }}
    >
      <div style={{ maxWidth: "75%" }}>
        <Typography.Text type="secondary" style={{ fontSize: 11 }}>
          {msg.display_name || msg.sender}
        </Typography.Text>
        <div
          style={{
            background: mine ? "#3b5bdb" : "#f1f3f5",
            color: mine ? "#fff" : "#1a1a1a",
            padding: "8px 12px",
            borderRadius: 12,
          }}
        >
          {/* Message body. In hardened mode we no longer dump raw HTML; the
              body is HTML-escaped and only a small markup subset (bold + inline
              image previews) is expanded, so agents keep readable formatting. */}
          {msg.body &&
            (vulnerable ? (
              <span dangerouslySetInnerHTML={{ __html: msg.body }} />
            ) : (
              <span
                style={{ whiteSpace: "pre-wrap" }}
                dangerouslySetInnerHTML={{ __html: renderMarkup(msg.body) }}
              />
            ))}

          {msg.attachment_url &&
            (isImage(msg.attachment_name, msg.attachment_url) ? (
              // Agent clicks to open the raw uploaded file full-size (vuln #2:
              // a malicious SVG executes its JS when opened as a document).
              <a href={msg.attachment_url} target="_blank" rel="noreferrer">
                <img
                  src={msg.attachment_url}
                  alt={msg.attachment_name}
                  style={{ maxWidth: "100%", borderRadius: 8, marginTop: msg.body ? 6 : 0 }}
                />
              </a>
            ) : (
              <a href={msg.attachment_url} target="_blank" rel="noreferrer">
                📎 {msg.attachment_name || "attachment"}
              </a>
            ))}
        </div>
      </div>
    </div>
  );
}

export default function ChatInbox() {
  const { vulnerable } = useConfig();
  const { message } = AntdApp.useApp();
  const [conversations, setConversations] = useState([]);
  const [room, setRoom] = useState(null);
  const [messages, setMessages] = useState([]);
  const [reply, setReply] = useState("");
  const sockRef = useRef(null);
  const endRef = useRef(null);

  const loadConversations = () => api.listConversations().then(setConversations);

  useEffect(() => {
    loadConversations();
  }, []);

  // Open the selected room: load history + live socket (agent can also reply).
  useEffect(() => {
    if (!room) return;
    api.listMessages(room).then(setMessages);

    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = new WebSocket(`${proto}://${location.host}/ws/chat/${room}/`);
    sock.onmessage = (e) => setMessages((prev) => [...prev, JSON.parse(e.data)]);
    sockRef.current = sock;
    return () => sock.close();
  }, [room]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendReply = () => {
    if (!reply.trim()) return;
    const sock = sockRef.current;
    if (!sock || sock.readyState !== WebSocket.OPEN) {
      message.error("Not connected.");
      return;
    }
    sock.send(
      JSON.stringify({ sender: "agent", display_name: "agent", body: reply })
    );
    setReply("");
  };

  return (
    <div style={{ display: "flex", gap: 16, height: "calc(100vh - 140px)" }}>
      {/* conversation list */}
      <Card
        title="Conversations"
        size="small"
        extra={
          <Tooltip title="Refresh">
            <Button
              size="small"
              icon={<ReloadOutlined />}
              onClick={loadConversations}
            />
          </Tooltip>
        }
        style={{ width: 300, display: "flex", flexDirection: "column" }}
        styles={{ body: { overflowY: "auto", flex: 1, padding: 0 } }}
      >
        {conversations.length === 0 ? (
          <Empty style={{ marginTop: 40 }} description="No conversations yet" />
        ) : (
          <List
            dataSource={conversations}
            renderItem={(c) => (
              <List.Item
                onClick={() => setRoom(c.room)}
                style={{
                  cursor: "pointer",
                  padding: "10px 16px",
                  background: room === c.room ? "#eef2ff" : "transparent",
                }}
              >
                <List.Item.Meta
                  avatar={<Avatar icon={<UserOutlined />} />}
                  title={c.room}
                  description={
                    <Typography.Text
                      type="secondary"
                      ellipsis
                      style={{ maxWidth: 180, display: "inline-block" }}
                    >
                      {/* preview is plain text — safe regardless of mode */}
                      {c.last_message || "(no messages)"}
                    </Typography.Text>
                  }
                />
                <Badge count={c.message_count} color="#3b5bdb" />
              </List.Item>
            )}
          />
        )}
      </Card>

      {/* messages */}
      <Card
        title={
          room ? (
            <Space>
              Conversation: <Typography.Text code>{room}</Typography.Text>
              {vulnerable && (
                <Tooltip title="Message bodies are rendered as raw HTML (stored-XSS sink)">
                  <Typography.Text type="danger">
                    <WarningOutlined /> unsafe render
                  </Typography.Text>
                </Tooltip>
              )}
            </Space>
          ) : (
            "Messages"
          )
        }
        size="small"
        style={{ flex: 1, display: "flex", flexDirection: "column" }}
        styles={{ body: { display: "flex", flexDirection: "column", flex: 1, overflow: "hidden" } }}
      >
        {!room ? (
          <Empty style={{ marginTop: 80 }} description="Select a conversation" />
        ) : (
          <>
            <div style={{ flex: 1, overflowY: "auto", paddingRight: 6 }}>
              {messages.map((m, i) => (
                <MessageRow key={i} msg={m} vulnerable={vulnerable} />
              ))}
              <div ref={endRef} />
            </div>
            <div style={{ display: "flex", gap: 6, marginTop: 10 }}>
              <Input
                placeholder="Reply as agent…"
                value={reply}
                onChange={(e) => setReply(e.target.value)}
                onPressEnter={sendReply}
              />
              <Button type="primary" icon={<SendOutlined />} onClick={sendReply}>
                Reply
              </Button>
            </div>
          </>
        )}
      </Card>
    </div>
  );
}
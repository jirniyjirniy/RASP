import { useEffect, useRef, useState } from "react";
import {
  Button,
  Input,
  Upload,
  Avatar,
  Typography,
  Spin,
  App as AntdApp,
} from "antd";
import {
  MessageOutlined,
  CloseOutlined,
  SendOutlined,
  PictureOutlined,
  CustomerServiceOutlined,
} from "@ant-design/icons";
import { api } from "../api/client";

// Per-visitor room id, persisted so the same browser keeps its conversation.
function getRoom() {
  let r = localStorage.getItem("rasp_room");
  if (!r) {
    r = "guest-" + Math.random().toString(36).slice(2, 8);
    localStorage.setItem("rasp_room", r);
  }
  return r;
}

function isImage(name = "", url = "") {
  return /\.(png|jpe?g|gif|webp|bmp|svg)$/i.test(name || url);
}

function Bubble({ msg }) {
  const mine = msg.sender === "customer";
  return (
    <div
      style={{
        display: "flex",
        justifyContent: mine ? "flex-end" : "flex-start",
        marginBottom: 8,
      }}
    >
      <div
        style={{
          maxWidth: "78%",
          background: mine ? "#3b5bdb" : "#f1f3f5",
          color: mine ? "#fff" : "#1a1a1a",
          padding: "8px 12px",
          borderRadius: 12,
          borderBottomRightRadius: mine ? 2 : 12,
          borderBottomLeftRadius: mine ? 12 : 2,
        }}
      >
        {/* Customer-side render is intentionally SAFE (plain text / <img>).
            The XSS sink is the admin inbox, not here. */}
        {msg.body && <div style={{ whiteSpace: "pre-wrap" }}>{msg.body}</div>}
        {msg.attachment_url &&
          (isImage(msg.attachment_name, msg.attachment_url) ? (
            // Click opens the raw uploaded file (vuln #2: a malicious SVG runs
            // its JS when opened as a document).
            <a href={msg.attachment_url} target="_blank" rel="noreferrer">
              <img
                src={msg.attachment_url}
                alt={msg.attachment_name}
                style={{ maxWidth: "100%", borderRadius: 8, marginTop: msg.body ? 6 : 0 }}
              />
            </a>
          ) : (
            <a
              href={msg.attachment_url}
              target="_blank"
              rel="noreferrer"
              style={{ color: mine ? "#fff" : "#3b5bdb" }}
            >
              📎 {msg.attachment_name || "attachment"}
            </a>
          ))}
      </div>
    </div>
  );
}

export default function ChatWidget() {
  const { message } = AntdApp.useApp();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const sockRef = useRef(null);
  const startedRef = useRef(false);
  const endRef = useRef(null);
  const room = getRoom();

  // Connect + load history the first time the widget is opened.
  useEffect(() => {
    if (!open || startedRef.current) return;
    startedRef.current = true;
    setLoading(true);
    api
      .listMessages(room)
      .then(setMessages)
      .catch(() => {})
      .finally(() => setLoading(false));

    const proto = location.protocol === "https:" ? "wss" : "ws";
    const sock = new WebSocket(`${proto}://${location.host}/ws/chat/${room}/`);
    sock.onmessage = (e) => setMessages((prev) => [...prev, JSON.parse(e.data)]);
    sockRef.current = sock;
  }, [open, room]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  const sendPayload = (payload) => {
    const sock = sockRef.current;
    if (!sock || sock.readyState !== WebSocket.OPEN) {
      message.error("Not connected yet, try again in a moment.");
      return false;
    }
    sock.send(JSON.stringify({ sender: "customer", display_name: room, ...payload }));
    return true;
  };

  const sendText = () => {
    if (!text.trim()) return;
    if (sendPayload({ body: text })) setText("");
  };

  const handleUpload = async (file) => {
    setUploading(true);
    try {
      const res = await api.upload(file); // VULNERABLE: server accepts anything
      sendPayload({ attachment_url: res.url, attachment_name: res.name });
    } catch (err) {
      message.error(err?.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
    }
    return false; // prevent antd's default upload
  };

  return (
    <>
      {!open && (
        <Button
          type="primary"
          shape="circle"
          size="large"
          icon={<MessageOutlined />}
          onClick={() => setOpen(true)}
          style={{
            position: "fixed",
            right: 24,
            bottom: 24,
            width: 56,
            height: 56,
            boxShadow: "0 6px 18px rgba(0,0,0,.25)",
            zIndex: 1000,
          }}
        />
      )}

      {open && (
        <div
          style={{
            position: "fixed",
            right: 24,
            bottom: 24,
            width: 360,
            height: 520,
            background: "#fff",
            borderRadius: 14,
            boxShadow: "0 12px 40px rgba(0,0,0,.28)",
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            zIndex: 1000,
          }}
        >
          {/* header */}
          <div
            style={{
              background: "#10182b",
              color: "#fff",
              padding: "12px 14px",
              display: "flex",
              alignItems: "center",
              gap: 10,
            }}
          >
            <Avatar style={{ background: "#3b5bdb" }} icon={<CustomerServiceOutlined />} />
            <div style={{ lineHeight: 1.2 }}>
              <div style={{ fontWeight: 600 }}>Support</div>
              <Typography.Text style={{ color: "#9fb3ff", fontSize: 12 }}>
                We typically reply in a few minutes
              </Typography.Text>
            </div>
            <div style={{ flex: 1 }} />
            <Button
              type="text"
              icon={<CloseOutlined style={{ color: "#fff" }} />}
              onClick={() => setOpen(false)}
            />
          </div>

          {/* messages */}
          <div style={{ flex: 1, overflowY: "auto", padding: 12, background: "#fafbfc" }}>
            {loading ? (
              <Spin style={{ display: "block", marginTop: 40 }} />
            ) : messages.length === 0 ? (
              <Typography.Text type="secondary">
                Send us a message — you can attach images too.
              </Typography.Text>
            ) : (
              messages.map((m, i) => <Bubble key={i} msg={m} />)
            )}
            <div ref={endRef} />
          </div>

          {/* input */}
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 6,
              padding: 10,
              borderTop: "1px solid #eee",
            }}
          >
            <Upload accept="image/*" showUploadList={false} beforeUpload={handleUpload}>
              <Button
                icon={<PictureOutlined />}
                loading={uploading}
                title="Attach image"
              />
            </Upload>
            <Input
              placeholder="Type a message…"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onPressEnter={sendText}
            />
            <Button type="primary" icon={<SendOutlined />} onClick={sendText} />
          </div>
        </div>
      )}
    </>
  );
}
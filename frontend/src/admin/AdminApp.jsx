import { Routes, Route, Navigate, useNavigate, useLocation, Link } from "react-router-dom";
import { Layout, Menu, Button, Spin, Typography, Tag, Result } from "antd";
import {
  AppstoreOutlined,
  MessageOutlined,
  LogoutOutlined,
  ShopOutlined,
} from "@ant-design/icons";
import { AuthProvider, useAuth } from "../context/AuthContext";
import { useConfig } from "../context/ConfigContext";
import Login from "./Login";
import ProductsAdmin from "./ProductsAdmin";
import ChatInbox from "./ChatInbox";

const { Sider, Header, Content } = Layout;

function AdminShell() {
  const { user, loading, logout } = useAuth();
  const { vulnerable } = useConfig();
  const navigate = useNavigate();
  const location = useLocation();

  if (loading) return <Spin fullscreen tip="Loading…" />;
  if (!user || !user.is_staff) return <Login />;

  const selected = location.pathname.includes("/chats") ? "chats" : "products";

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider theme="dark" breakpoint="lg" collapsedWidth="0">
        <div
          style={{
            color: "#fff",
            padding: 16,
            fontSize: 18,
            fontWeight: 700,
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <ShopOutlined /> ShopLab Admin
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selected]}
          onClick={({ key }) => navigate(`/admin/${key}`)}
          items={[
            { key: "products", icon: <AppstoreOutlined />, label: "Products" },
            { key: "chats", icon: <MessageOutlined />, label: "Chats" },
          ]}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: "#fff",
            display: "flex",
            alignItems: "center",
            gap: 12,
            paddingInline: 24,
            borderBottom: "1px solid #f0f0f0",
          }}
        >
          {vulnerable ? <Tag color="red">VULNERABLE</Tag> : <Tag color="green">FIXED</Tag>}
          <div style={{ flex: 1 }} />
          <Link to="/">View shop</Link>
          <Typography.Text strong>{user.username}</Typography.Text>
          <Button icon={<LogoutOutlined />} onClick={logout}>
            Logout
          </Button>
        </Header>
        <Content style={{ margin: 24 }}>
          <Routes>
            <Route index element={<Navigate to="products" replace />} />
            <Route path="products" element={<ProductsAdmin />} />
            <Route path="chats" element={<ChatInbox />} />
            <Route
              path="*"
              element={<Result status="404" title="Not found" />}
            />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}

export default function AdminApp() {
  return (
    <AuthProvider>
      <AdminShell />
    </AuthProvider>
  );
}
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Layout,
  Row,
  Col,
  Card,
  Typography,
  Tag,
  Button,
  Spin,
  Empty,
  App as AntdApp,
} from "antd";
import { ShopOutlined, SettingOutlined } from "@ant-design/icons";
import { api } from "../api/client";
import { useConfig } from "../context/ConfigContext";
import ChatWidget from "../components/ChatWidget";

const { Header, Content, Footer } = Layout;

// Deterministic pastel gradient per product so cards look distinct without
// needing real product images.
function gradientFor(seed) {
  let h = 0;
  for (const ch of seed) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `linear-gradient(135deg, hsl(${h} 70% 60%), hsl(${(h + 60) % 360} 70% 50%))`;
}

function ProductCard({ product, onAdd }) {
  return (
    <Card
      hoverable
      styles={{ body: { padding: 16 } }}
      cover={
        <div
          style={{
            height: 160,
            background: gradientFor(product.name),
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: "#fff",
            fontSize: 42,
            fontWeight: 700,
          }}
        >
          {product.name.slice(0, 1).toUpperCase()}
        </div>
      }
    >
      <Card.Meta
        title={product.name}
        description={
          <Typography.Paragraph
            type="secondary"
            ellipsis={{ rows: 2 }}
            style={{ marginBottom: 0, minHeight: 44 }}
          >
            {product.description || "No description."}
          </Typography.Paragraph>
        }
      />
      <div
        style={{
          marginTop: 12,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <Typography.Title level={4} style={{ margin: 0 }}>
          ${product.price}
        </Typography.Title>
        <Button type="primary" onClick={() => onAdd(product)}>
          Add to cart
        </Button>
      </div>
    </Card>
  );
}

export default function Storefront() {
  const { vulnerable, ready } = useConfig();
  const { message } = AntdApp.useApp();
  const [products, setProducts] = useState(null);

  useEffect(() => {
    api
      .listProducts()
      .then(setProducts)
      .catch(() => setProducts([]));
  }, []);

  const onAdd = (p) => message.success(`Added “${p.name}” to cart`);

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header
        style={{
          display: "flex",
          alignItems: "center",
          gap: 12,
          background: "#10182b",
        }}
      >
        <ShopOutlined style={{ color: "#7aa2ff", fontSize: 22 }} />
        <Typography.Title level={3} style={{ color: "#fff", margin: 0 }}>
          ShopLab
        </Typography.Title>
        <div style={{ flex: 1 }} />
        {ready &&
          (vulnerable ? (
            <Tag color="red">VULNERABLE</Tag>
          ) : (
            <Tag color="green">FIXED</Tag>
          ))}
        <Link to="/admin">
          <Button icon={<SettingOutlined />}>Admin</Button>
        </Link>
      </Header>

      <Content style={{ padding: "32px 48px", maxWidth: 1200, margin: "0 auto", width: "100%" }}>
        <Typography.Title level={2}>Featured products</Typography.Title>
        <Typography.Paragraph type="secondary">
          Browse the catalogue and chat with support using the bubble in the
          bottom-right corner.
        </Typography.Paragraph>

        {products === null ? (
          <Spin size="large" style={{ display: "block", marginTop: 80 }} />
        ) : products.length === 0 ? (
          <Empty description="No products yet" style={{ marginTop: 80 }} />
        ) : (
          <Row gutter={[24, 24]} style={{ marginTop: 16 }}>
            {products.map((p) => (
              <Col key={p.id} xs={24} sm={12} md={8} lg={6}>
                <ProductCard product={p} onAdd={onAdd} />
              </Col>
            ))}
          </Row>
        )}
      </Content>

      <Footer style={{ textAlign: "center", color: "#94a3b8" }}>
        ShopLab — educational security lab with intentional vulnerabilities. Do
        not deploy publicly.
      </Footer>

      <ChatWidget />
    </Layout>
  );
}
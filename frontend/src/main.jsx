import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { ConfigProvider as AntdConfigProvider, App as AntdApp } from "antd";
import "antd/dist/reset.css";

import App from "./App";
import { ConfigProvider } from "./context/ConfigContext";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <AntdConfigProvider theme={{ token: { colorPrimary: "#3b5bdb" } }}>
      <AntdApp>
        <ConfigProvider>
          <BrowserRouter>
            <App />
          </BrowserRouter>
        </ConfigProvider>
      </AntdApp>
    </AntdConfigProvider>
  </React.StrictMode>
);
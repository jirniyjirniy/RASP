import { createContext, useContext, useEffect, useState } from "react";
import { api, ensureCsrf } from "../api/client";

const ConfigContext = createContext({ vulnerable: true, ready: false });

export function ConfigProvider({ children }) {
  const [state, setState] = useState({ vulnerable: true, ready: false });

  useEffect(() => {
    (async () => {
      await ensureCsrf();
      try {
        const cfg = await api.getConfig();
        setState({ vulnerable: cfg.vulnerable, ready: true });
      } catch {
        setState({ vulnerable: true, ready: true });
      }
    })();
  }, []);

  return (
    <ConfigContext.Provider value={state}>{children}</ConfigContext.Provider>
  );
}

export const useConfig = () => useContext(ConfigContext);
import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import LimiteDeError from "./components/LimiteDeError";
import { AuthProvider } from "./context/AuthContext";
import { SitioProvider } from "./context/SitioContext";
import "./index.css";
import "./utils/instalacion"; // escucha el aviso de Chrome desde el arranque

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <LimiteDeError>
      <BrowserRouter>
        <AuthProvider>
          <SitioProvider>
            <App />
          </SitioProvider>
        </AuthProvider>
      </BrowserRouter>
    </LimiteDeError>
  </React.StrictMode>
);

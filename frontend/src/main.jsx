import { Component } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./index.css";

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <main className="mx-auto max-w-xl px-6 py-20 text-center text-[#182220]">
          <h1 className="font-legal text-2xl font-semibold text-[#142320]">
            LegalLens AI hit a display error
          </h1>
          <p className="mt-2 text-sm text-[#5b6461]">
            {this.state.error?.message || "Unexpected rendering error."}
          </p>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="mt-5 rounded-lg bg-[#142320] px-4 py-2 text-xs font-medium text-white"
          >
            Reload page
          </button>
        </main>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById("root")).render(
  <ErrorBoundary>
    <App />
  </ErrorBoundary>
);

import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <main>
        <h1>Task and Project Tracker</h1>
        <p>Frontend scaffold initialized.</p>
      </main>
    </QueryClientProvider>
  </StrictMode>
);

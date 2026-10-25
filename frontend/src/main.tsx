import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";

import App from "./App";
import { CourseDataProvider } from "./context/CourseDataContext";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SupportingDocumentsProvider } from "./context/SupportingDocumentsContext";
import "./i18n";
import "./index.css";
import {resetPreviousLocalData} from './utils/localDataReset';

resetPreviousLocalData();

const queryClient=new QueryClient({defaultOptions:{queries:{retry:1,staleTime:15000,refetchOnWindowFocus:false}}});

ReactDOM.createRoot(document.getElementById("app")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
    <BrowserRouter>
        <CourseDataProvider>
          <SupportingDocumentsProvider>
            <App />
          </SupportingDocumentsProvider>
        </CourseDataProvider>
    </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);

import { uiText, useLocale } from './i18n/ui';
import { useEffect, lazy, Suspense } from "react";
import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";

import Layout from "./components/Layout";
const AssessmentMatrixPage=lazy(()=>import("./pages/AssessmentMatrixPage"));
const AssessmentPage=lazy(()=>import("./pages/AssessmentPage"));
const BlueprintPage=lazy(()=>import("./pages/BlueprintPage"));
const CLOsPage=lazy(()=>import("./pages/CLOsPage"));
const CourseInfoPage=lazy(()=>import("./pages/CourseInfoPage"));
const CourseMatrixPage=lazy(()=>import("./pages/CourseMatrixPage"));
const CourseReportPage=lazy(()=>import("./pages/CourseReportPage"));
const GeneratePage=lazy(()=>import("./pages/GeneratePage"));
const QACourseFilesPage=lazy(()=>import("./pages/QACourseFilesPage"));
const QAEvidencePage=lazy(()=>import("./pages/QAEvidencePage"));
const QAIndicatorPage=lazy(()=>import("./pages/QAIndicatorPage"));
const QAOutputPage=lazy(()=>import("./pages/QAOutputPage"));
const QAOverviewPage=lazy(()=>import("./pages/QAOverviewPage"));
const QAStandardPage=lazy(()=>import("./pages/QAStandardPage"));
const ResourcesPage=lazy(()=>import("./pages/ResourcesPage"));
const SchedulePage=lazy(()=>import("./pages/SchedulePage"));
const SupportingDocumentsPage=lazy(()=>import("./pages/SupportingDocumentsPage"));
const TeachingMatrixPage=lazy(()=>import("./pages/TeachingMatrixPage"));

function App() {useLocale();
  const { i18n } = useTranslation();
  const location = useLocation();
  const isRtl = i18n.resolvedLanguage === "ar";

  useEffect(() => {
    document.documentElement.dir = isRtl ? "rtl" : "ltr";
    document.documentElement.lang = i18n.language;
    document.body.dataset.route = location.pathname;
  }, [i18n.language, isRtl, location.pathname]);

  return (
    <div className={isRtl ? "font-arabic" : "font-sans"}>
      <Layout>
        <Suspense fallback={<div className="p-8">{uiText("Loading course section…")}</div>}>
        <Routes>
          <Route path="/" element={<Navigate to="/qa" replace />} />
          <Route path="/qa" element={<QAOverviewPage />} />
          <Route path="/qa/standards/:standardId" element={<QAStandardPage />} />
          <Route path="/qa/indicators/:indicatorId" element={<QAIndicatorPage />} />
          <Route path="/qa/evidence" element={<QAEvidencePage />} />
          <Route path="/qa/course-files" element={<QACourseFilesPage />} />
          <Route path="/qa/outputs" element={<QAOutputPage />} />
          <Route path="/course-info" element={<CourseInfoPage />} />
          <Route path="/clos" element={<CLOsPage />} />
          <Route path="/schedule" element={<SchedulePage />} />
          <Route path="/assessment" element={<AssessmentPage />} />
          <Route path="/resources" element={<ResourcesPage />} />
          <Route path="/course-matrix" element={<CourseMatrixPage />} />
          <Route path="/teaching-matrix" element={<TeachingMatrixPage />} />
          <Route path="/assessment-matrix" element={<AssessmentMatrixPage />} />
          <Route path="/blueprint" element={<BlueprintPage />} />
          <Route path="/course-report" element={<CourseReportPage />} />
          <Route path="/supporting-documents" element={<SupportingDocumentsPage />} />
          <Route path="/generate" element={<GeneratePage />} />
          <Route path="*" element={<Navigate to="/qa" replace />} />
        </Routes>
        </Suspense>
      </Layout>
    </div>
  );
}

export default App;

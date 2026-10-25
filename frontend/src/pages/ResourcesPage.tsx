import { uiText, useLocale } from '../i18n/ui';
import FormField from "../components/FormField";
import PageFrame from "../components/PageFrame";
import { useCourseData } from "../context/CourseDataContext";

function ResourcesPage() {useLocale();
  const { state, updateValue } = useCourseData();

  const resources = [
    ["main_reference", "Main Reference"],
    ["other_references", "Other References"],
    ["electronic_sources", "Electronic Sources"],
    ["learning_platform", "Learning Platform"],
    ["other_resources", "Other Learning Resources"],
    ["devices", "Devices / Instruments"],
    ["supplies", "Supplies"],
    ["electronic_programs", "Electronic Programs"],
    ["skill_labs", "Skill Labs / Simulators"],
    ["virtual_labs", "Virtual Labs"],
    ["other_facilities", "Other Facilities"],
  ] as const;

  return (
    <PageFrame
      title={uiText("Learning Resources")}
      description={uiText("List the required references and supportive facilities exactly once and reuse them across outputs.")}
    >
      <div className="grid gap-5 md:grid-cols-2">
        {resources.map(([key, label]) => (
          <FormField
            key={key}
            label={label}
            type="textarea"
            rows={4}
            value={state.resources[key]}
            onChange={(value) => updateValue(["resources", key], value)}
          />
        ))}
      </div>
    </PageFrame>
  );
}

export default ResourcesPage;

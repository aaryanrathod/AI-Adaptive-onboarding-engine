import { useMemo, useState } from "react";

function UploadForm({ onSubmit, isBusy }) {
  const [resumeFile, setResumeFile] = useState(null);
  const [jobDescriptionFile, setJobDescriptionFile] = useState(null);
  const [validationError, setValidationError] = useState("");

  const canSubmit = useMemo(
    () => Boolean(resumeFile && jobDescriptionFile && !isBusy),
    [resumeFile, jobDescriptionFile, isBusy]
  );

  const validatePdf = (file) => {
    if (!file) {
      return "";
    }

    const isPdf = file.type === "application/pdf" || file.name.toLowerCase().endsWith(".pdf");
    if (!isPdf) {
      return "Only PDF files are supported.";
    }

    return "";
  };

  const handleFileChange = (event, setter) => {
    const file = event.target.files?.[0] || null;
    const validationMessage = validatePdf(file);
    setValidationError(validationMessage);
    setter(validationMessage ? null : file);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!resumeFile || !jobDescriptionFile) {
      setValidationError("Please provide both Resume and Job Description PDFs.");
      return;
    }

    setValidationError("");
    await onSubmit({ resumeFile, jobDescriptionFile });
  };

  return (
    <form className="upload-form" onSubmit={handleSubmit}>
      <label className="file-field" htmlFor="resume-upload">
        <span className="file-label">Resume PDF</span>
        <input
          id="resume-upload"
          name="resume"
          type="file"
          accept="application/pdf,.pdf"
          onChange={(event) => handleFileChange(event, setResumeFile)}
          disabled={isBusy}
        />
        <span className="file-name">{resumeFile ? resumeFile.name : "No file selected"}</span>
      </label>

      <label className="file-field" htmlFor="jd-upload">
        <span className="file-label">Job Description PDF</span>
        <input
          id="jd-upload"
          name="job_description"
          type="file"
          accept="application/pdf,.pdf"
          onChange={(event) => handleFileChange(event, setJobDescriptionFile)}
          disabled={isBusy}
        />
        <span className="file-name">
          {jobDescriptionFile ? jobDescriptionFile.name : "No file selected"}
        </span>
      </label>

      {validationError && <p className="error-text">{validationError}</p>}

      <button className="primary-btn" type="submit" disabled={!canSubmit}>
        {isBusy ? "Processing..." : "Generate Adaptive Roadmap"}
      </button>
    </form>
  );
}

export default UploadForm;

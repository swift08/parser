import { useState } from "react";
import { useNavigate } from "react-router-dom";
import FileDropzone from "../components/FileDropzone";
import Loader from "../components/Loader";
import { analyzeJobDescription, runMatching, uploadResumes } from "../services/api";

function UploadPage() {
  const navigate = useNavigate();
  const [files, setFiles] = useState([]);
  const [jdText, setJdText] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async () => {
    setError("");
    if (!files.length) {
      setError("Please upload at least one PDF resume.");
      return;
    }
    if (!jdText.trim()) {
      setError("Please enter a Job Description.");
      return;
    }

    try {
      setLoading(true);
      await uploadResumes(files);
      const jdResponse = await analyzeJobDescription(jdText);
      await runMatching(jdResponse.job_description_id);
      navigate(`/results?jobDescriptionId=${jdResponse.job_description_id}`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to process resumes.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page">
      <div className="container">
        <h1>AI Resume Matching System</h1>
        <p className="subtext">Upload resumes, paste JD, and rank top candidates instantly.</p>
        <FileDropzone files={files} setFiles={setFiles} />

        <div className="card">
          <h3>Job Description</h3>
          <textarea
            rows={10}
            placeholder="Paste job description here..."
            value={jdText}
            onChange={(e) => setJdText(e.target.value)}
          />
          <button onClick={handleSubmit} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze & Match Candidates"}
          </button>
          {error && <p className="error">{error}</p>}
        </div>

        {loading && <Loader text="Parsing resumes and ranking candidates..." />}
      </div>
    </div>
  );
}

export default UploadPage;

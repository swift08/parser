import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Loader from "../components/Loader";
import ScoreBar from "../components/ScoreBar";
import { fetchResults, getCsvDownloadUrl } from "../services/api";

function ResultsPage() {
  const [searchParams] = useSearchParams();
  const jobDescriptionId = searchParams.get("jobDescriptionId");
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(true);
  const [skillFilter, setSkillFilter] = useState("");
  const [topOnly, setTopOnly] = useState(false);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const data = await fetchResults({ jobDescriptionId });
        setResults(data.results || []);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [jobDescriptionId]);

  const filtered = useMemo(() => {
    return results
      .filter((item) => (topOnly ? item.score >= 70 : true))
      .filter((item) =>
        skillFilter.trim()
          ? item.matching_skills.some((skill) =>
              skill.toLowerCase().includes(skillFilter.toLowerCase())
            )
          : true
      );
  }, [results, topOnly, skillFilter]);

  if (loading) return <Loader text="Loading ranked candidates..." />;

  return (
    <div className="page">
      <div className="container">
        <div className="row space-between">
          <h2>Candidate Ranking Dashboard</h2>
          <a href={getCsvDownloadUrl(jobDescriptionId)} className="button-link">
            Download CSV
          </a>
        </div>
        <div className="filters">
          <label>
            Filter by matching skill
            <input
              value={skillFilter}
              onChange={(e) => setSkillFilter(e.target.value)}
              placeholder="e.g. react, python"
            />
          </label>
          <label className="checkbox">
            <input type="checkbox" checked={topOnly} onChange={(e) => setTopOnly(e.target.checked)} />
            Top candidates only (score 70+)
          </label>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Score</th>
                <th>Matching Skills</th>
                <th>Missing Skills</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((candidate) => (
                <tr key={candidate.result_id}>
                  <td>{candidate.candidate_name || "Unknown"}</td>
                  <td>
                    <ScoreBar score={candidate.score} />
                  </td>
                  <td>{candidate.matching_skills.join(", ") || "-"}</td>
                  <td>{candidate.missing_skills.join(", ") || "-"}</td>
                  <td>
                    <Link to={`/candidate/${candidate.resume_id}`} className="button-link small">
                      View Details
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {!filtered.length && <p>No candidates match the current filter.</p>}
        <Link to="/" className="button-link secondary">
          Back to Upload
        </Link>
      </div>
    </div>
  );
}

export default ResultsPage;

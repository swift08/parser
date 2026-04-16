import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Loader from "../components/Loader";
import { fetchCandidateDetail } from "../services/api";

function HighlightList({ title, items }) {
  return (
    <div className="card">
      <h4>{title}</h4>
      {items?.length ? (
        <ul className="list">
          {items.map((item, idx) => (
            <li key={`${item}-${idx}`}>{item}</li>
          ))}
        </ul>
      ) : (
        <p>-</p>
      )}
    </div>
  );
}

function CandidateDetailPage() {
  const { id } = useParams();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const response = await fetchCandidateDetail(id);
        setData(response);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id]);

  if (loading) return <Loader text="Loading candidate profile..." />;
  if (!data) return <p>Candidate not found.</p>;

  const candidate = data.parsed_data || {};

  return (
    <div className="page">
      <div className="container">
        <h2>{candidate.name || "Candidate Profile"}</h2>
        <div className="card">
          <p>
            <strong>Email:</strong> {candidate.email || "-"}
          </p>
          <p>
            <strong>Phone:</strong> {candidate.phone || "-"}
          </p>
          <p>
            <strong>Experience:</strong> {candidate.experience_years || 0} years
          </p>
        </div>

        <HighlightList title="Skills" items={candidate.skills} />
        <HighlightList title="Experience Roles" items={candidate.experience_roles} />
        <HighlightList title="Education" items={candidate.education} />
        <HighlightList title="Projects" items={candidate.projects} />
        <HighlightList title="Keywords (Matched Context)" items={candidate.keywords} />

        <Link to="/results" className="button-link secondary">
          Back to Results
        </Link>
      </div>
    </div>
  );
}

export default CandidateDetailPage;

function ScoreBar({ score }) {
  return (
    <div className="score-wrap">
      <div className="score-track">
        <div className="score-fill" style={{ width: `${Math.min(score, 100)}%` }} />
      </div>
      <span>{score}%</span>
    </div>
  );
}

export default ScoreBar;

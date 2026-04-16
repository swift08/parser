function Loader({ text = "Processing..." }) {
  return (
    <div className="loader-wrap">
      <div className="loader" />
      <p>{text}</p>
    </div>
  );
}

export default Loader;

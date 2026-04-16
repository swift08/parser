import { useCallback } from "react";
import { useDropzone } from "react-dropzone";

function FileDropzone({ files, setFiles }) {
  const onDrop = useCallback(
    (acceptedFiles) => {
      const pdfs = acceptedFiles.filter((file) => file.type === "application/pdf");
      setFiles((prev) => [...prev, ...pdfs]);
    },
    [setFiles]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
  });

  return (
    <div className="card">
      <h3>Upload Resumes</h3>
      <div className={`dropzone ${isDragActive ? "active" : ""}`} {...getRootProps()}>
        <input {...getInputProps()} />
        <p>Drag & drop PDF resumes here, or click to select files</p>
      </div>
      {files.length > 0 && (
        <ul className="file-list">
          {files.map((file, index) => (
            <li key={`${file.name}-${index}`}>{file.name}</li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default FileDropzone;

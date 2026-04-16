import axios from "axios";

const api = axios.create({
  baseURL: "http://127.0.0.1:8000",
});

export async function uploadResumes(files) {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  const { data } = await api.post("/upload-resumes", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return data;
}

export async function analyzeJobDescription(jdText) {
  const { data } = await api.post("/analyze-jd", { jd_text: jdText });
  return data;
}

export async function runMatching(jobDescriptionId) {
  const { data } = await api.post(`/match?job_description_id=${jobDescriptionId}`);
  return data;
}

export async function fetchResults({ topN = "", jobDescriptionId = "" } = {}) {
  const params = new URLSearchParams();
  if (topN) params.append("top_n", topN);
  if (jobDescriptionId) params.append("job_description_id", jobDescriptionId);
  const { data } = await api.get(`/results?${params.toString()}`);
  return data;
}

export async function fetchCandidateDetail(id) {
  const { data } = await api.get(`/results/${id}`);
  return data;
}

export function getCsvDownloadUrl(jobDescriptionId) {
  const params = new URLSearchParams();
  if (jobDescriptionId) params.append("job_description_id", jobDescriptionId);
  return `${api.defaults.baseURL}/results-csv?${params.toString()}`;
}

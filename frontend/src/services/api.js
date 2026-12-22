
const API_BASE_URL = "http://127.0.0.1:8000";

// Common response handler
async function handleResponse(response) {
  const contentType = response.headers.get("content-type") || "";

  const data = contentType.includes("application/json")
    ? await response.json()
    : null;

  if (!response.ok) {
    throw new Error(
      data?.detail || `Request failed (${response.status})`
    );
  }

  return data;
}

// Common authenticated request
async function authenticatedRequest(endpoint, token, options = {}) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...options.headers,
    },
  });

  return handleResponse(response);
}

// Register
export async function registerUser(name, email, password) {
  const response = await fetch(`${API_BASE_URL}/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ name, email, password }),
  });

  return handleResponse(response);
}

// Login
export async function loginUser(email, password) {
  const formData = new URLSearchParams();
  formData.append("username", email);
  formData.append("password", password);

  const response = await fetch(`${API_BASE_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/x-www-form-urlencoded",
    },
    body: formData,
  });

  return handleResponse(response);
}

// Upload image
export async function uploadImage(file, token) {
  const formData = new FormData();
  formData.append("file", file);

  return authenticatedRequest("/upload", token, {
    method: "POST",
    body: formData,
  });
}

// Get permanent user upload history
export async function getUploadHistory(token) {
  return authenticatedRequest("/history", token);
}

// Get case details
export async function getCaseDetails(caseId, token) {
  return authenticatedRequest(
    `/cases/${encodeURIComponent(caseId)}`,
    token
  );
}

// Get processed image records
export async function getProcessedImages(caseId, token) {
  return authenticatedRequest(
    `/cases/${encodeURIComponent(caseId)}/processed-images`,
    token
  );
}

// Get original uploaded image
export async function getOriginalImage(caseId, imageId, token) {
  const response = await fetch(
    `${API_BASE_URL}/cases/${encodeURIComponent(caseId)}/images/${encodeURIComponent(imageId)}/original`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("Could not load original image.");
  }

  return response.blob();
}

// Get processed image
export async function getProcessedImage(caseId, processedId, token) {
  const response = await fetch(
    `${API_BASE_URL}/cases/${encodeURIComponent(caseId)}/processed-images/${encodeURIComponent(processedId)}/image`,
    {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    }
  );

  if (!response.ok) {
    throw new Error("Could not load processed image.");
  }

  return response.blob();
}

// Get preprocessing report
export async function getPreprocessingReport(caseId, processedId, token) {
  return authenticatedRequest(
    `/cases/${encodeURIComponent(caseId)}/processed-images/${encodeURIComponent(processedId)}/report`,
    token
  );
}

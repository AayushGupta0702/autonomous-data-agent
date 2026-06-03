const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

export async function uploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/uploads`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Failed to upload file.");
  }

  return response.json();
}

export async function listFiles() {
  const response = await fetch(`${API_BASE_URL}/uploads`);
  if (!response.ok) {
    throw new Error("Failed to fetch files.");
  }
  return response.json();
}

export async function deleteFile(fileId) {
  const response = await fetch(`${API_BASE_URL}/uploads/${fileId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("Failed to delete file.");
  }
  return response.json();
}

export async function createSession(fileId) {
  const response = await fetch(`${API_BASE_URL}/chat/session`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ file_id: fileId }),
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Failed to create chat session.");
  }

  return response.json();
}

export async function listSessions() {
  const response = await fetch(`${API_BASE_URL}/chat/sessions`);
  if (!response.ok) {
    throw new Error("Failed to fetch chat sessions.");
  }
  return response.json();
}

export async function deleteSession(sessionId) {
  const response = await fetch(`${API_BASE_URL}/chat/session/${sessionId}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    throw new Error("Failed to delete session.");
  }
  return response.json();
}

export async function sendMessage(sessionId, message) {
  const response = await fetch(`${API_BASE_URL}/chat/message`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ session_id: sessionId, message }),
  });

  if (!response.ok) {
    const err = await response.json();
    throw new Error(err.detail || "Failed to send message.");
  }

  return response.json();
}

export async function getSessionMessages(sessionId) {
  const response = await fetch(`${API_BASE_URL}/chat/session/${sessionId}`);
  if (!response.ok) {
    throw new Error("Failed to fetch message history.");
  }
  return response.json();
}

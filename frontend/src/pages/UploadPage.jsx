
import { useState, useEffect } from "react";
import {
  loginUser,
  registerUser,
  uploadImage,
  getUploadHistory,
} from "../services/api";
import "../styles/UploadPage.css";

function UploadPage() {
  const [mode, setMode] = useState("login");
  const [activePage, setActivePage] = useState("dashboard");

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const [token, setToken] = useState(
    sessionStorage.getItem("dermai_token") || ""
  );

  const [profileName, setProfileName] = useState(
    localStorage.getItem("dermai_profile_name") || ""
  );

  const [profileInput, setProfileInput] = useState(
    localStorage.getItem("dermai_profile_name") || ""
  );

  const [emailNotifications, setEmailNotifications] = useState(
    localStorage.getItem("dermai_email_notifications") === "true"
  );

  const [compactView, setCompactView] = useState(
    localStorage.getItem("dermai_compact_view") === "true"
  );

  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [dimensions, setDimensions] = useState(null);

  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);

  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const allowedTypes = ["image/jpeg", "image/png"];
  const MAX_SIZE = 5 * 1024 * 1024;

  // Load permanent upload and prediction history
  async function loadHistory(authToken) {
    if (!authToken) return;

    setHistoryLoading(true);

    try {
      const data = await getUploadHistory(authToken);

      const records = (data.history || []).map((item) => ({
        ...item,

        date: item.created_at
          ? new Date(
              item.created_at.replace(" ", "T") + "Z"
            ).toLocaleString()
          : "Date unavailable",

        status: item.status || "Uploaded",

        prediction:
          item.prediction_status === "completed" &&
          item.predicted_label
            ? item.predicted_label
            : "Unavailable",

        confidence:
          item.confidence !== null &&
          item.confidence !== undefined
            ? `${(item.confidence * 100).toFixed(2)}%`
            : "N/A",

        model_version: item.model_version || "N/A",
      }));

      setHistory(records);
    } catch (err) {
      console.error("History loading failed:", err.message);
      setError("Could not load your upload history. Please try again.");
    } finally {
      setHistoryLoading(false);
    }
  }

  // Load history after login
  useEffect(() => {
    if (token) {
      loadHistory(token);
    } else {
      setHistory([]);
    }
  }, [token]);

  // Clean up preview URL
  useEffect(() => {
    return () => {
      if (preview) URL.revokeObjectURL(preview);
    };
  }, [preview]);

  function processSelectedFile(selectedFile) {
    if (!selectedFile) return;

    setError("");
    setMessage("");
    setResult(null);

    if (!allowedTypes.includes(selectedFile.type)) {
      setError("Please select a JPG or PNG image.");
      return;
    }

    if (selectedFile.size > MAX_SIZE) {
      setError("Image size must be below 5 MB.");
      return;
    }

    const imageURL = URL.createObjectURL(selectedFile);
    const image = new Image();

    image.onload = () => {
      if (image.width < 32 || image.height < 32) {
        URL.revokeObjectURL(imageURL);
        setError("Image must be at least 32 × 32 pixels.");
        return;
      }

      setPreview((old) => {
        if (old) URL.revokeObjectURL(old);
        return imageURL;
      });

      setFile(selectedFile);

      setDimensions({
        width: image.width,
        height: image.height,
      });
    };

    image.onerror = () => {
      URL.revokeObjectURL(imageURL);
      setError("Invalid image file.");
    };

    image.src = imageURL;
  }

  function handleFileChange(event) {
    const selectedFile = event.target.files[0];
    event.target.value = "";
    processSelectedFile(selectedFile);
  }

  function handleDrop(event) {
    event.preventDefault();

    const selectedFile = event.dataTransfer.files[0];
    processSelectedFile(selectedFile);
  }

  function removeImage() {
    setFile(null);
    setPreview("");
    setDimensions(null);
    setResult(null);
    setError("");
    setMessage("");
  }

  async function handleRegister(event) {
    event.preventDefault();

    setError("");
    setMessage("");
    setLoading(true);

    try {
      await registerUser(name.trim(), email.trim(), password);

      setMode("login");
      setPassword("");
      setMessage("Account created successfully. Please login.");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleLogin(event) {
    event.preventDefault();

    setError("");
    setMessage("");
    setLoading(true);

    try {
      const data = await loginUser(email.trim(), password);

      if (!data.access_token) {
        throw new Error("Access token not received.");
      }

      sessionStorage.setItem("dermai_token", data.access_token);

      setToken(data.access_token);
      setPassword("");
      setEmail(data.email || email.trim());
      setProfileName(data.name || "");
      setProfileInput(data.name || "");

      if (data.name) {
        localStorage.setItem("dermai_profile_name", data.name);
      }

      setActivePage("dashboard");
      setMessage("Login successful!");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleUpload() {
    if (!file || !token || loading) return;

    setLoading(true);
    setError("");
    setMessage("");
    setResult(null);

    try {
      const data = await uploadImage(file, token);

      setResult(data);

      await loadHistory(token);

      setMessage("Image uploaded and AI analysis completed!");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function handleLogout() {
    sessionStorage.removeItem("dermai_token");

    setToken("");
    setPassword("");

    removeImage();

    setHistory([]);
    setMessage("");
    setError("");

    setMode("login");
    setActivePage("dashboard");
  }

  function switchMode(nextMode) {
    setMode(nextMode);
    setError("");
    setMessage("");
    setPassword("");
  }

  function navigate(page) {
    setActivePage(page);
    setError("");
    setMessage("");

    if (page === "history" && token) {
      loadHistory(token);
    }
  }

  function saveProfile(event) {
    event.preventDefault();

    const updatedName = profileInput.trim();

    if (!updatedName) {
      setError("Please enter your name.");
      return;
    }

    localStorage.setItem("dermai_profile_name", updatedName);

    setProfileName(updatedName);
    setMessage("Profile updated successfully!");
    setError("");
  }

  function toggleCompactView(checked) {
    setCompactView(checked);

    localStorage.setItem(
      "dermai_compact_view",
      String(checked)
    );
  }

  function toggleEmailNotifications(checked) {
    setEmailNotifications(checked);

    localStorage.setItem(
      "dermai_email_notifications",
      String(checked)
    );
  }

  const displayName = profileName || "DermAI User";
  const avatarLetter = displayName.charAt(0).toUpperCase();

  const completedPredictions = history.filter(
    (item) => item.prediction_status === "completed"
  ).length;

  if (!token) {
    return (
      <main className="auth-page">
        <div className="auth-brand">
          <span className="brand-symbol">D</span>
          <span>
            DermAI<span className="brand-dot">.</span>
          </span>
        </div>

        <div className="auth-layout">
          <div className="auth-intro">
            <span className="eyebrow">AI-POWERED SKIN ANALYSIS</span>

            <h1>Smarter skin health starts here.</h1>

            <p>
              Securely upload skin images and manage your analysis
              records through DermAI.
            </p>

            <div className="auth-feature">
              <span>✓</span> Secure image uploads
            </div>

            <div className="auth-feature">
              <span>✓</span> Image preprocessing
            </div>

            <div className="auth-feature">
              <span>✓</span> AI-powered image analysis
            </div>
          </div>

          <section className="login-card">
            <span className="eyebrow">WELCOME TO DERMAI</span>

            <h2>
              {mode === "login"
                ? "Sign in to your account"
                : "Create your account"}
            </h2>

            <p>
              {mode === "login"
                ? "Enter your details to continue."
                : "Register to access your DermAI workspace."}
            </p>

            <form
              onSubmit={mode === "login" ? handleLogin : handleRegister}
            >
              {mode === "register" && (
                <>
                  <label>Full name</label>

                  <input
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Your full name"
                    minLength={2}
                    maxLength={100}
                    autoComplete="name"
                    required
                  />
                </>
              )}

              <label>Email address</label>

              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Enter your email"
                autoComplete="email"
                required
              />

              <label>Password</label>

              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                minLength={mode === "register" ? 8 : undefined}
                maxLength={128}
                autoComplete={
                  mode === "login"
                    ? "current-password"
                    : "new-password"
                }
                required
              />

              <button type="submit" disabled={loading}>
                {loading
                  ? "Please wait..."
                  : mode === "login"
                    ? "Sign In"
                    : "Create Account"}
              </button>
            </form>

            <p className="auth-switch">
              {mode === "login"
                ? "Don't have an account?"
                : "Already have an account?"}{" "}

              <button
                type="button"
                className="text-btn"
                onClick={() =>
                  switchMode(mode === "login" ? "register" : "login")
                }
                disabled={loading}
              >
                {mode === "login" ? "Register" : "Login"}
              </button>
            </p>
          </section>
        </div>

        {error && <div className="error-message">{error}</div>}
        {message && <div className="success-message">{message}</div>}

        <footer>
          © 2026 DermAI · AI Skin Analysis Platform
        </footer>
      </main>
    );
  }

  return (
    <div className={`dashboard-layout ${compactView ? "compact-view" : ""}`}>
      <aside className="sidebar">
        <div className="sidebar-brand">
          <span className="brand-symbol">D</span>

          <span>
            DermAI<span className="brand-dot">.</span>
          </span>
        </div>

        <div className="sidebar-label">WORKSPACE</div>

        <button
          className={`nav-item ${activePage === "dashboard" ? "active" : ""}`}
          onClick={() => navigate("dashboard")}
        >
          <span>▦</span> Overview
        </button>

        <button
          className={`nav-item ${activePage === "analysis" ? "active" : ""}`}
          onClick={() => navigate("analysis")}
        >
          <span>◎</span> AI Analysis
        </button>

        <button
          className={`nav-item ${activePage === "history" ? "active" : ""}`}
          onClick={() => navigate("history")}
        >
          <span>◷</span> Analysis History
        </button>

        <div className="sidebar-label">INFORMATION</div>

        <button
          className={`nav-item ${activePage === "about" ? "active" : ""}`}
          onClick={() => navigate("about")}
        >
          <span>ⓘ</span> About DermAI
        </button>

        <div className="sidebar-label">ACCOUNT</div>

        <button
          className={`nav-item ${activePage === "profile" ? "active" : ""}`}
          onClick={() => navigate("profile")}
        >
          <span>♙</span> My Profile
        </button>

        <button
          className={`nav-item ${activePage === "settings" ? "active" : ""}`}
          onClick={() => navigate("settings")}
        >
          <span>⚙</span> Settings
        </button>

        <div className="sidebar-bottom">
          <div className="sidebar-user">
            <div className="user-avatar">{avatarLetter}</div>

            <div>
              <strong>{displayName}</strong>
              <small>Signed in</small>
            </div>
          </div>

          <button className="logout-btn" onClick={handleLogout}>
            ↪ Logout
          </button>
        </div>
      </aside>

      <main className="dashboard-main">
        <header className="dashboard-topbar">
          <div>
            <span className="topbar-caption">DERMAI WORKSPACE</span>

            <h2>
              {activePage === "dashboard" && "Overview"}
              {activePage === "analysis" && "AI Skin Analysis"}
              {activePage === "history" && "Analysis History"}
              {activePage === "about" && "About DermAI"}
              {activePage === "profile" && "My Profile"}
              {activePage === "settings" && "Settings"}
            </h2>
          </div>

          <div className="topbar-status">
            <span className="status-dot"></span>
            System Online
          </div>
        </header>

        {/* DASHBOARD */}

        {activePage === "dashboard" && (
          <section className="dashboard-content">
            <div className="welcome-banner">
              <div>
                <span className="eyebrow">
                  YOUR SKIN ANALYSIS WORKSPACE
                </span>

                <h1>Welcome to DermAI</h1>

                <p>
                  Upload and manage your skin images in one secure workspace.
                </p>

                <button onClick={() => navigate("analysis")}>
                  Start New Analysis →
                </button>
              </div>

              <div className="welcome-art">✳</div>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <span className="stat-icon">▧</span>

                <p>Total Uploaded Cases</p>

                <h2>{history.length}</h2>

                <small>Your recorded uploads</small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">◎</span>

                <p>AI Predictions</p>

                <h2>{completedPredictions}</h2>

                <small>Completed model predictions</small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">◷</span>

                <p>Recent Activity</p>

                <h2>{history.length ? "Active" : "None"}</h2>

                <small>Upload activity</small>
              </div>
            </div>

            <div className="section-heading">
              <div>
                <h2>Quick Actions</h2>

                <p>Continue working with your DermAI workspace.</p>
              </div>
            </div>

            <div className="quick-grid">
              <button
                className="quick-card"
                onClick={() => navigate("analysis")}
              >
                <span>＋</span>

                <h3>Upload Skin Image</h3>

                <p>Select an image to start the upload process.</p>

                <strong>Open Analysis →</strong>
              </button>

              <button
                className="quick-card"
                onClick={() => navigate("history")}
              >
                <span>◷</span>

                <h3>View History</h3>

                <p>Review your previously uploaded cases.</p>

                <strong>View Records →</strong>
              </button>

              <button
                className="quick-card"
                onClick={() => navigate("about")}
              >
                <span>ⓘ</span>

                <h3>Project Information</h3>

                <p>Learn about the DermAI system and workflow.</p>

                <strong>Learn More →</strong>
              </button>
            </div>

            <div className="notice-card">
              <strong>Important information</strong>

              <p>
                DermAI is an educational project. Its experimental AI
                predictions are not medical diagnoses and should not
                be used to make medical decisions.
              </p>
            </div>
          </section>
        )}

        {/* AI ANALYSIS */}

        {activePage === "analysis" && (
          <section className="dashboard-content analysis-workspace">
            <div className="page-intro">
              <span className="eyebrow">DERMAI · IMAGE PROCESSING</span>

              <h1>AI Skin Analysis</h1>

              <p>
                Upload a skin image to begin the image processing workflow.
              </p>
            </div>

            <div className="analysis-info-strip">
              <div><span>✓</span> Secure image upload</div>
              <div><span>✓</span> Automatic preprocessing</div>
              <div><span>✓</span> AI model prediction</div>
            </div>

            <div className="upload-card redesigned-upload">
              <div className="card-heading">
                <div>
                  <span className="eyebrow">NEW ANALYSIS</span>

                  <h2>Upload Skin Image</h2>

                  <p>
                    Select a clear image of the skin area you want to process.
                  </p>
                </div>

                <span className="upload-card-icon">↥</span>
              </div>

              {!preview ? (
                <label
                  className="drop-area redesigned-drop"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={handleDrop}
                >
                  <span className="upload-icon">↥</span>

                  <strong>Drag your image here</strong>

                  <span className="drop-subtitle">
                    or click below to browse files
                  </span>

                  <span className="browse-button">Browse Images</span>

                  <small>
                    Supported formats: JPG, JPEG, PNG · Maximum size: 5 MB
                  </small>

                  <input
                    type="file"
                    accept="image/jpeg,image/png"
                    onChange={handleFileChange}
                    hidden
                  />
                </label>
              ) : (
                <div className="preview-section redesigned-preview">
                  <div className="preview-heading">
                    <div>
                      <strong>Image selected successfully</strong>

                      <p>Review your image before uploading.</p>
                    </div>

                    <span className="preview-ready">Ready</span>
                  </div>

                  <img src={preview} alt="Selected skin image preview" />

                  <div className="file-details">
                    <strong>{file?.name}</strong>

                    {dimensions && (
                      <small>
                        {dimensions.width} × {dimensions.height} pixels
                      </small>
                    )}
                  </div>

                  <div className="preview-actions">
                    <label className="secondary-btn">
                      Replace Image

                      <input
                        type="file"
                        accept="image/jpeg,image/png"
                        onChange={handleFileChange}
                        hidden
                      />
                    </label>

                    <button className="remove-btn" onClick={removeImage}>
                      Remove Image
                    </button>
                  </div>
                </div>
              )}

              <div className="upload-guidelines">
                <strong>Image requirements</strong>

                <p>
                  Use a clear, well-lit image. Minimum dimensions:
                  32 × 32 pixels.
                </p>
              </div>

              {file && (
                <button
                  className="upload-btn redesigned-upload-btn"
                  onClick={handleUpload}
                  disabled={loading}
                >
                  {loading ? "Processing image..." : "Upload Image →"}
                </button>
              )}
            </div>

            {/* AI RESULT */}

            {result && (
              <div className="result-dashboard">
                <div className="result-header">
                  <div className="result-success-icon">✓</div>

                  <div className="result-heading-text">
                    <span className="eyebrow">UPLOAD COMPLETED</span>

                    <h2>Image Uploaded Successfully</h2>

                    <p>
                      Your image has been received and processed by DermAI.
                    </p>
                  </div>

                  <span className="result-status">Uploaded</span>
                </div>

                <div className="result-body">
                  <div className="result-image-panel">
                    <span className="result-label">UPLOADED IMAGE</span>

                    {preview && (
                      <img src={preview} alt="Uploaded image preview" />
                    )}

                    <p>{file?.name || result.filename}</p>

                    {dimensions && (
                      <small>
                        {dimensions.width} × {dimensions.height} pixels
                      </small>
                    )}
                  </div>

                  <div className="result-details">
                    <div className="result-detail-card">
                      <span>CASE IDENTIFICATION</span>

                      <strong>{result.case_id || "Not available"}</strong>
                    </div>

                    <div className="result-detail-card">
                      <span>IMAGE IDENTIFICATION</span>

                      <strong>{result.image_id || "Not available"}</strong>
                    </div>

                    <div className="result-detail-card">
                      <span>FILE NAME</span>

                      <strong>
                        {result.filename || file?.name || "Not available"}
                      </strong>
                    </div>

                    <div className="result-detail-card">
                      <span>UPLOAD STATUS</span>

                      <strong className="result-green">
                        Successfully Uploaded
                      </strong>
                    </div>
                  </div>
                </div>

                {/* PREDICTION DETAILS */}

                <div className="processing-status">
                  <div className="processing-title">
                    <span className="processing-dot"></span>

                    <strong>AI Prediction Result</strong>
                  </div>

                  {result.prediction?.status === "completed" ? (
                    <>
                      <div className="result-detail-card">
                        <span>MODEL PREDICTION</span>

                        <strong>
                          {result.prediction.predicted_label}
                        </strong>
                      </div>

                      <div className="result-detail-card">
                        <span>MODEL CONFIDENCE SCORE</span>

                        <strong>
                          {result.prediction.confidence_percent}%
                        </strong>
                      </div>

                      <div className="result-detail-card">
                        <span>MODEL VERSION</span>

                        <strong>
                          {result.prediction.model_version}
                        </strong>
                      </div>

                      <span className="pending-badge">
                        Experimental Prediction
                      </span>

                      <p>
                        The model generated this class estimate using
                        MobileNetV3-Large. The score is not a clinically
                        validated probability.
                      </p>
                    </>
                  ) : (
                    <>
                      <span className="pending-badge">
                        Prediction Unavailable
                      </span>

                      <p>
                        {result.prediction?.message ||
                          "The model could not generate a prediction."}
                      </p>
                    </>
                  )}
                </div>

                <div className="result-disclaimer">
                  <strong>Important Medical Disclaimer</strong>

                  <p>
                    DermAI is an educational project and is not a medical
                    diagnosis. Model predictions may be inaccurate and
                    must not be used to make medical decisions. Please
                    consult a qualified healthcare professional for
                    medical concerns.
                  </p>
                </div>

                <button
                  className="result-history-button"
                  onClick={() => navigate("history")}
                >
                  View Analysis History →
                </button>
              </div>
            )}
          </section>
        )}

        {/* ANALYSIS HISTORY */}

        {activePage === "history" && (
          <section className="dashboard-content">
            <div className="page-intro">
              <span className="eyebrow">YOUR RECORDS</span>

              <h1>Analysis History</h1>

              <p>
                Review your previously uploaded images and saved records.
              </p>
            </div>

            <div className="history-card">
              {historyLoading ? (
                <div className="empty-state">
                  <h3>Loading your history...</h3>

                  <p>Please wait while your records are retrieved.</p>
                </div>
              ) : history.length === 0 ? (
                <div className="empty-state">
                  <span>◷</span>

                  <h3>No records yet</h3>

                  <p>Your uploaded cases will appear here.</p>

                  <button onClick={() => navigate("analysis")}>
                    Upload an Image
                  </button>
                </div>
              ) : (
                <div className="history-table-wrap">
                  <table className="history-table">
                    <thead>
                      <tr>
                        <th>Case ID</th>
                        <th>Filename</th>
                        <th>Date</th>
                        <th>Upload Status</th>
                        <th>AI Result</th>
                        <th>Confidence</th>
                      </tr>
                    </thead>

                    <tbody>
                      {history.map((item) => (
                        <tr key={item.image_id}>
                          <td>{item.case_id}</td>

                          <td>{item.filename}</td>

                          <td>{item.date}</td>

                          <td>
                            <span className="history-status">
                              {item.status}
                            </span>
                          </td>

                          <td>
                            {item.prediction_status === "completed"
                              ? item.predicted_label
                              : "Unavailable"}
                          </td>

                          <td>
                            {item.confidence}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </section>
        )}

        {/* ABOUT */}

        {activePage === "about" && (
          <section className="dashboard-content">
            <div className="page-intro">
              <span className="eyebrow">GET TO KNOW US</span>

              <h1>About DermAI</h1>

              <p>
                Skin Disease Detection from Mobile Images Using Deep Learning.
              </p>
            </div>

            <div className="about-card">
              <div className="about-symbol">D</div>

              <h2>DermAI</h2>

              <p>
                DermAI is an AI and machine learning project designed to
                explore skin image analysis using deep learning techniques.
                The system provides secure image uploads, preprocessing
                and experimental model-based predictions using
                MobileNetV3-Large.
              </p>
            </div>

            <div className="stats-grid">
              <div className="stat-card">
                <p>Technology</p>

                <h2>Deep Learning</h2>

                <small>AI / ML</small>
              </div>

              <div className="stat-card">
                <p>Image Processing</p>

                <h2>224 × 224</h2>

                <small>Preprocessing target size</small>
              </div>

              <div className="stat-card">
                <p>AI Architecture</p>

                <h2>MobileNetV3</h2>

                <small>Large architecture</small>
              </div>
            </div>

            <div className="notice-card">
              <strong>Medical disclaimer</strong>

              <p>
                DermAI is an educational project. Its experimental
                predictions are not a substitute for professional
                medical advice, diagnosis or treatment.
              </p>
            </div>
          </section>
        )}

        {/* PROFILE */}

        {activePage === "profile" && (
          <section className="dashboard-content">
            <div className="page-intro">
              <span className="eyebrow">ACCOUNT INFORMATION</span>

              <h1>My Profile</h1>

              <p>View and update your local profile information.</p>
            </div>

            <div className="profile-grid">
              <div className="profile-card profile-summary">
                <div className="profile-avatar-large">
                  {avatarLetter}
                </div>

                <h2>{displayName}</h2>

                <p>Signed-in account</p>

                <span className="account-active-badge">
                  Account Active
                </span>
              </div>

              <div className="profile-card profile-form-card">
                <h2>Personal Information</h2>

                <p>
                  Update the display name shown in your workspace.
                </p>

                <form className="profile-form" onSubmit={saveProfile}>
                  <label>Full Name</label>

                  <input
                    type="text"
                    value={profileInput}
                    onChange={(e) => setProfileInput(e.target.value)}
                    placeholder="Enter your name"
                    maxLength={100}
                    required
                  />

                  <label>Email Address</label>

                  <input
                    type="email"
                    value={email}
                    placeholder="Email address"
                    readOnly
                  />

                  <button type="submit">Save Changes</button>
                </form>

                <small className="profile-note">
                  Profile name is saved locally in this browser.
                </small>
              </div>
            </div>
          </section>
        )}

        {/* SETTINGS */}

        {activePage === "settings" && (
          <section className="dashboard-content">
            <div className="page-intro">
              <span className="eyebrow">PREFERENCES</span>

              <h1>Settings</h1>

              <p>Manage your DermAI workspace preferences.</p>
            </div>

            <div className="settings-card">
              <h2>General Preferences</h2>

              <p>Customize how your workspace is displayed.</p>

              <div className="setting-row">
                <div>
                  <strong>Compact View</strong>

                  <p>Use reduced spacing across the workspace.</p>
                </div>

                <label className="setting-toggle">
                  <input
                    type="checkbox"
                    checked={compactView}
                    onChange={(e) => toggleCompactView(e.target.checked)}
                  />

                  <span className="toggle-slider"></span>
                </label>
              </div>

              <div className="setting-row">
                <div>
                  <strong>Email Notifications</strong>

                  <p>Save your notification preference for future use.</p>
                </div>

                <label className="setting-toggle">
                  <input
                    type="checkbox"
                    checked={emailNotifications}
                    onChange={(e) =>
                      toggleEmailNotifications(e.target.checked)
                    }
                  />

                  <span className="toggle-slider"></span>
                </label>
              </div>
            </div>

            <div className="settings-card security-card">
              <h2>Account &amp; Security</h2>

              <p>Information about your current session.</p>

              <div className="security-row">
                <span>Account Status</span>

                <strong>Signed In</strong>
              </div>

              <div className="security-row">
                <span>Authentication</span>

                <strong>JWT Token</strong>
              </div>

              <div className="security-row">
                <span>Application</span>

                <strong>DermAI</strong>
              </div>

              <button
                className="settings-logout-btn"
                onClick={handleLogout}
              >
                Logout from DermAI
              </button>
            </div>

            <p className="settings-note">
              These preferences are stored locally in your browser.
              Notification delivery is not enabled by these settings.
            </p>
          </section>
        )}

        {error && <div className="error-message">{error}</div>}

        {message && <div className="success-message">{message}</div>}

        <footer>
          © 2026 DermAI · AI Skin Analysis Platform
        </footer>
      </main>
    </div>
  );
}

export default UploadPage;

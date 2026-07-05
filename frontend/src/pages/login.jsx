import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { API } from "../services/api";

function Login() {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setLoading(true);
        setError("");

        try {
            const response = await API.post("/login", { email, password });
            localStorage.setItem("user", JSON.stringify(response.data.user));
            alert("Login successful!");
            navigate("/home");
        } catch (err) {
            setError(err.response?.data?.error || "Login failed");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div
        style={{
            maxWidth: "400px",
            margin: "80px auto",
            padding: "20px",
            border: "1px solid #ccc",
            borderRadius: "10px",
        }}
        >
        <h2>Login</h2>

        {error && <p style={{ color: "red" }}>{error}</p>}

        <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={{ width: "100%", marginBottom: "10px", padding: "10px" }}
        />

        <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ width: "100%", marginBottom: "10px", padding: "10px" }}
        />

        <button
            onClick={handleSubmit}
            disabled={loading}
            style={{
            width: "100%",
            padding: "10px",
            cursor: loading ? "not-allowed" : "pointer",
            opacity: loading ? 0.6 : 1,
            }}
        >
            {loading ? "Logging in..." : "Login"}
        </button>

        <p style={{ marginTop: "15px", textAlign: "center" }}>
            Don't have an account? <Link to="/register">Sign up</Link>
        </p>
        </div>
    );
}

export default Login;
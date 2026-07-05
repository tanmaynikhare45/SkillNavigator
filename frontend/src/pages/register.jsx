import { useState } from "react";
import { useNavigate } from "react-router-dom";

function Register() {
    const navigate = useNavigate();
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [phone, setPhone] = useState("");
    const [password, setPassword] = useState("");

    const handleRegister = async () => {
    try {
    const response = await fetch("http://127.0.0.1:5000/register", {
        method: "POST",
        headers: {
        "Content-Type": "application/json",
        },
        body: JSON.stringify({
        name,
        email,
        phone,
        password,
        }),
    });

    const data = await response.json();

    if (response.ok) {
        alert("Registration Successful!");
        navigate("/");
    } else {
        alert(data.error);
    }
    } catch (error) {
    alert("Server Error");
    }
};

    return (
        <div
        style={{
            maxWidth: "400px",
            margin: "50px auto",
            padding: "20px",
            border: "1px solid #ccc",
            borderRadius: "10px",
        }}
        >
        <h2>Register</h2>

        <input
            type="text"
            placeholder="Name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={{ width: "100%", marginBottom: "10px", padding: "10px" }}
        />

        <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={{ width: "100%", marginBottom: "10px", padding: "10px" }}
        />

        <input
            type="text"
            placeholder="Phone"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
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
            onClick={handleRegister}
            style={{
                width: "100%",
                padding: "10px",
                cursor: "pointer",
            }}
            >
    Register
</button>
        </div>
    );
}

export default Register;
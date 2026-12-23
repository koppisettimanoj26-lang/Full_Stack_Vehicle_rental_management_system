
import { useState } from "react";
import api from "../services/api";
import { useNavigate } from "react-router-dom";
import { toast } from "react-toastify";

function Register() {

  const navigate = useNavigate();

  const [user, setUser] = useState({
    name: "",
    email: "",
    password: ""
  });

  const [loading, setLoading] = useState(false);

  function handleChange(e) {
    setUser({
      ...user,
      [e.target.name]: e.target.value
    });
  }

  async function handleSubmit(e) {
    e.preventDefault();

    setLoading(true);

    try {

      // Step 1: Register user in FastAPI
      await api.post("/auth/register", user);

      // Step 2: Request email OTP
      await api.post("/auth/send-otp", {
        email: user.email
      });

      toast.success("Registration successful! OTP sent to your email.");

      // Step 3: Navigate to OTP verification page
      navigate("/verify-otp", {
        state: {
          email: user.email
        }
      });

    } catch (error) {

      const message =
        error.response?.data?.detail ||
        "Registration failed. Please try again.";

      toast.error(message);

    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-container">
      <div className="auth-card">

        <form onSubmit={handleSubmit}>

          <input
            type="text"
            name="name"
            placeholder="Name"
            value={user.name}
            onChange={handleChange}
            required
          />

          <input
            type="email"
            name="email"
            placeholder="Email"
            value={user.email}
            onChange={handleChange}
            required
          />

          <input
            type="password"
            name="password"
            placeholder="Password"
            value={user.password}
            onChange={handleChange}
            minLength={8}
            maxLength={50}
            required
          />

          <button
            className="submit-btn"
            type="submit"
            disabled={loading}
          >
            {loading ? "Registering..." : "Register"}
          </button>

        </form>

      </div>
    </div>
  );
}

export default Register;

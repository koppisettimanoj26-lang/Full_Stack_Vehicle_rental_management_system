
import { useState } from "react";
import api from "../services/api";
import { useNavigate } from "react-router-dom";
import { loadUserWishlist } from "../app/store";
import { toast } from "react-toastify";

function Login() {

  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {

    e.preventDefault();
    setLoading(true);

    try {

      // Send login credentials to FastAPI
      const response = await api.post("/auth/login", {
        email: email.trim(),
        password: password
      });

      const loggedInUser = response.data;

      // Store user details without password
      const userData = {
        id: loggedInUser.id,
        name: loggedInUser.name,
        email: loggedInUser.email,
        role: loggedInUser.role
      };

      // Save user in sessionStorage
      sessionStorage.setItem(
        "user",
        JSON.stringify(userData)
      );

      // Load user's wishlist
      loadUserWishlist();

      toast.success(`Welcome ${loggedInUser.name}!`);

      if (
        userData.role === "admin" ||
        userData.role === "user"
      ) {
        navigate("/", { replace: true });
      } else {
        sessionStorage.removeItem("user");
        toast.error("Invalid user role!");
      }

    } catch (error) {

      console.log("Login error:", error);
      console.log("Backend response:", error.response?.data);

      toast.error(
        error.response?.data?.detail ||
        "Login failed. Please try again."
      );

    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-container">

      <div className="auth-card">

        <form onSubmit={handleSubmit}>

          <input
            type="email"
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />

          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button
            className="submit-btn"
            type="submit"
            disabled={loading}
          >
            {loading ? "Logging in..." : "Login"}
          </button>

        </form>

      </div>

    </div>
  );
}

export default Login;

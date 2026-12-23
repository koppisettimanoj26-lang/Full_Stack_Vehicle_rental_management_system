
import { useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { toast } from "react-toastify";
import api from "../services/api";
import "../pages/verify_otp.css";

function VerifyOTP() {

  const navigate = useNavigate();
  const location = useLocation();

  const email = location.state?.email || "";

  const [otp, setOtp] = useState("");
  const [loading, setLoading] = useState(false);
  const [resending, setResending] = useState(false);

  async function handleVerify(e) {

    e.preventDefault();

    if (!email) {
      toast.error("Email address not found. Please register again.");
      navigate("/register");
      return;
    }

    setLoading(true);

    try {

      await api.post("/auth/verify-otp", {
        email: email,
        otp: otp
      });

      toast.success("Email verified successfully!");

      navigate("/login");

    } catch (error) {

      toast.error(
        error.response?.data?.detail ||
        "OTP verification failed"
      );

    } finally {
      setLoading(false);
    }
  }

  async function handleResend() {

    if (!email) {
      toast.error("Email address not found");
      return;
    }

    setResending(true);

    try {

      await api.post("/auth/send-otp", {
        email: email
      });

      toast.success("OTP sent successfully!");

    } catch (error) {

      toast.error(
        error.response?.data?.detail ||
        "Unable to resend OTP"
      );

    } finally {
      setResending(false);
    }
  }

  return (

    <div className="auth-container">

      <div className="auth-card">

        <h2>Verify Your Email</h2>

        <p>
          Enter the six-digit OTP sent to:
        </p>

        <p>{email}</p>

        <form onSubmit={handleVerify}>

          <input
            type="text"
            placeholder="Enter 6-digit OTP"
            value={otp}
            onChange={(e) =>
              setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))
            }
            maxLength={6}
            inputMode="numeric"
            autoComplete="one-time-code"
            required
          />

          <button
            type="submit"
            className="submit-btn"
            disabled={loading || otp.length !== 6}
          >
            {loading ? "Verifying..." : "Verify OTP"}
          </button>

        </form>

        <button
          type="button"
          className="submit-btn"
          onClick={handleResend}
          disabled={resending}
        >
          {resending ? "Sending..." : "Resend OTP"}
        </button>

      </div>

    </div>

  );
}

export default VerifyOTP;

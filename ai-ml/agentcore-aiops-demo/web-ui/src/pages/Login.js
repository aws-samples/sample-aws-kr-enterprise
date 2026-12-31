import React, { useState } from "react";
import { Box, Paper, TextField, Button, Typography, Alert, Avatar } from "@mui/material";
import { signIn } from "../auth";

export default function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [challenge, setChallenge] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError(""); setBusy(true);
    try {
      if (challenge) {
        await challenge.complete(newPassword);
      } else {
        const r = await signIn(email.trim(), password);
        if (r.status === "NEW_PASSWORD_REQUIRED") setChallenge(r);
      }
    } catch (err) {
      setError(err.message || "로그인에 실패했습니다.");
    }
    setBusy(false);
  };

  return (
    <Box sx={{ display: "flex", justifyContent: "center", mt: 10 }}>
      <Paper sx={{ p: 4, width: 380 }} component="form" onSubmit={submit}>
        <Box sx={{ display: "flex", alignItems: "center", mb: 3 }}>
          <Avatar src="/logo.svg" variant="square" sx={{ width: 32, height: 32, mr: 1.5 }} />
          <Typography variant="h6" fontWeight={700}>AIOps Demo 로그인</Typography>
        </Box>
        {error && <Alert severity="error" sx={{ mb: 2 }}>{error}</Alert>}
        {challenge ? (
          <>
            <Alert severity="info" sx={{ mb: 2 }}>첫 로그인입니다. 새 비밀번호를 설정하세요 (12자 이상, 대·소문자와 숫자 포함).</Alert>
            <TextField label="새 비밀번호" type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)}
              fullWidth size="small" sx={{ mb: 2 }} autoComplete="new-password" required inputProps={{ "data-testid": "login-new-password" }} />
          </>
        ) : (
          <>
            <TextField label="이메일" value={email} onChange={e => setEmail(e.target.value)}
              fullWidth size="small" sx={{ mb: 2 }} autoComplete="username" required inputProps={{ "data-testid": "login-email" }} />
            <TextField label="비밀번호" type="password" value={password} onChange={e => setPassword(e.target.value)}
              fullWidth size="small" sx={{ mb: 2 }} autoComplete="current-password" required inputProps={{ "data-testid": "login-password" }} />
          </>
        )}
        <Button type="submit" variant="contained" fullWidth disabled={busy} data-testid="login-submit">
          {challenge ? "비밀번호 변경" : "로그인"}
        </Button>
      </Paper>
    </Box>
  );
}

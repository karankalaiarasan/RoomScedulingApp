import { initializeApp } from "https://www.gstatic.com/firebasejs/10.12.2/firebase-app.js";
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signOut,
  onAuthStateChanged
} from "https://www.gstatic.com/firebasejs/10.12.2/firebase-auth.js";

const app = initializeApp(FIREBASE_CONFIG);
const auth = getAuth(app);
const provider = new GoogleAuthProvider();

const loginBtn = document.getElementById("google-login-btn");
const logoutBtn = document.getElementById("logout-btn");
const userInfo = document.getElementById("user-info");

window.currentUser = null;
let loginInProgress = false;

function updateUI(user) {
  if (user) {
    window.currentUser = user;
    userInfo.textContent = `Logged in as ${user.email}`;
    loginBtn.style.display = "none";
    logoutBtn.style.display = "inline-block";
  } else {
    window.currentUser = null;
    userInfo.textContent = "Not logged in";
    loginBtn.style.display = "inline-block";
    logoutBtn.style.display = "none";
  }
}

if (loginBtn) {
  loginBtn.addEventListener("click", async () => {
    if (loginInProgress) {
      return;
    }

    loginInProgress = true;
    loginBtn.disabled = true;

    try {
      const result = await signInWithPopup(auth, provider);
      window.currentUser = result.user;
    } catch (error) {
      console.error(error);
      alert("Login failed: " + error.message);
    } finally {
      loginInProgress = false;
      loginBtn.disabled = false;
    }
  });
}

if (logoutBtn) {
  logoutBtn.addEventListener("click", async () => {
    try {
      await signOut(auth);
    } catch (error) {
      console.error(error);
      alert("Logout failed: " + error.message);
    }
  });
}

onAuthStateChanged(auth, (user) => {
  updateUI(user);
});

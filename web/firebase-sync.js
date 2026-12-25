import { initializeApp } from "https://www.gstatic.com/firebasejs/11.0.2/firebase-app.js";
import {
  getAuth,
  GoogleAuthProvider,
  onAuthStateChanged,
  signInWithPopup,
  signInWithEmailAndPassword,
  signOut,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-auth.js";
import {
  doc,
  getDoc,
  getFirestore,
  setDoc,
} from "https://www.gstatic.com/firebasejs/11.0.2/firebase-firestore.js";

const config = window.MARBLE_FIREBASE_CONFIG || {};
const configured = Boolean(config.apiKey && config.projectId && config.appId);

window.MarbleFirebase = {
  configured,
  async googleSignIn() {
    if (!configured) throw new Error("Firebase is not configured.");
    return signInWithPopup(auth, new GoogleAuthProvider());
  },
  async emailSignIn(email, password) {
    if (!configured) throw new Error("Firebase is not configured.");
    return signInWithEmailAndPassword(auth, email, password);
  },
  async signOut() {
    if (!configured) throw new Error("Firebase is not configured.");
    await signOut(auth);
  },
  async loadProgress() {
    if (!configured || !auth.currentUser) return null;
    const snapshot = await getDoc(doc(db, "players", auth.currentUser.uid));
    return snapshot.exists() ? snapshot.data().progress || null : null;
  },
  async saveProgress(progress) {
    if (!configured || !auth.currentUser) return false;
    await setDoc(doc(db, "players", auth.currentUser.uid), {
      displayName: auth.currentUser.displayName || auth.currentUser.email || "Marble Master",
      email: auth.currentUser.email || null,
      photoURL: auth.currentUser.photoURL || null,
      progress,
      updatedAt: new Date().toISOString(),
    }, { merge: true });
    return true;
  },
};

let auth = null;
let db = null;
if (configured) {
  const app = initializeApp(config);
  auth = getAuth(app);
  db = getFirestore(app);
  onAuthStateChanged(auth, (user) => {
    window.dispatchEvent(new CustomEvent("marble-auth-change", {
      detail: user ? {
        uid: user.uid,
        name: user.displayName || user.email || "Marble Master",
        email: user.email || "",
        photoURL: user.photoURL || "",
      } : null,
    }));
  });
} else {
  window.dispatchEvent(new CustomEvent("marble-auth-change", { detail: null }));
}

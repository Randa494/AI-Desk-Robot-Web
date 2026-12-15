// Everything that may change when the other teams send their work is here.
// Save the file, upload it, and reload the page.
// A published page (https) accepts only wss:// addresses, or ws://localhost.
//
// حطي العنوان بين العلامتين "  " بس، ومتمسحيش الفاصلة اللي في آخر السطر.

export const CONFIG = {

  // ===== 1) عنوان الـ AI (من Team 3) =====
  // مثال: "wss://example.com"
  SERVER_URL: "",                  // <-- حطي هنا

  // ===== 2) عنوان الروبوت (من Team 1) =====
  // العنوان الحالي مبدئي، غيريه لو بعتوا غيره
  ROBOT_URL: "ws://deskrobot.local:81",   // <-- حطي هنا

  // ===== 3) عنوان Smart Home (من Team 1) =====
  HOME_URL: "",                    // <-- حطي هنا

  // ===== 4) الأوامر الصوتية =====
  // خليها true لما الـ AI يتوصل ويتجرب (من غير علامات تنصيص)
  ALLOW_VOICE_COMMANDS: false,

  // ===== 5) حساسية التركيز (اختياري، وممكن من Settings) =====
  YAW_LIMIT: 20,             // لف الراس، بالدرجات
  PITCH_DOWN_LIMIT: 15,      // الراس لتحت، بالدرجات
  GAZE_LIMIT: 0.12,          // العين للجنب
  DISTRACTION_SECONDS: 3,    // ثواني قبل Distracted
  AWAY_SECONDS: 3,           // ثواني قبل Away
};

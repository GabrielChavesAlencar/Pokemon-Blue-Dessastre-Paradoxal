from qa.mapid_lab.android_m03_guarded_lab_start import _in_runtime, WINDOW, WINDOW_LONG
p = f"topResumedActivity=ActivityRecord{{a12 u0 {WINDOW} t2}}"
test = "Display #0\n  mCurrentFocus=Window{abc13 u0 %s}\n"
assert _in_runtime(p,test % WINDOW)
assert _in_runtime(p,test % WINDOW_LONG)
assert not _in_runtime(p,"Display #0\n  mCurrentFocus=null\n")
assert not _in_runtime(p,test % "com.android.inputmethod.latin/.LatinIME")
assert not _in_runtime(p,test % WINDOW + test % "android/.PermissionActivity")
assert not _in_runtime("topResumedActivity=ActivityRecord{ab1 u0 android/.PermissionActivity t1}",test % WINDOW)
print("M03_LAB_DISPLAY_FOCUS_PREFLIGHT_OK cases=6")

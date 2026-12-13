# Extra patches for the GTA SA Android port: lowrider D-pad, fog check, layout editor.
# The build workflow runs this from the repository root after unpacking the source zip.
import sys

def patch(path, old, new):
    s = open(path).read()
    if s.count(old) != 1:
        sys.exit("patch anchor not found exactly once in %s: %r" % (path, old[:60]))
    open(path, "w").write(s.replace(old, new, 1))

# ------------------------------------------------------------ lowrider D-pad
patch("port/linux/platform/osw_linux.cpp",
      "    return CTheScripts::bMiniGameInProgress != 0;\n}\n",
      "    return CTheScripts::bMiniGameInProgress != 0;\n}\n"
      "\n"
      "// Whether the player sits in a car with hydraulics (a lowrider)\n"
      "extern \"C\" bool PortPlayerInLowrider(void)\n"
      "{\n"
      "    CVehicle *vehicle = FindPlayerVehicle(-1, false);\n"
      "    return vehicle != NULL && (vehicle->hFlagsLocal & HF_HYDRAULICS_INSTALLED) != 0;\n"
      "}\n")

patch("port/linux/platform/window_sdl2.cpp",
      "extern \"C\" bool PortMiniGameInProgress(void);\n",
      "extern \"C\" bool PortMiniGameInProgress(void);\n"
      "extern \"C\" bool PortPlayerInLowrider(void);\n")

patch("port/linux/platform/window_sdl2.cpp",
      "        state->axes[PORT_PAD_AXIS_Y] = y;\n    }\n",
      "        state->axes[PORT_PAD_AXIS_Y] = y;\n    }\n"
      "    // a lowrider's suspension is the right stick: the D-pad pushes it too\n"
      "    if (index == 0 && PortPlayerInLowrider()) {\n"
      "        int rx = state->axes[PORT_PAD_AXIS_Z];\n"
      "        int ry = state->axes[PORT_PAD_AXIS_RZ];\n"
      "        if (state->buttons[13])\n"
      "            rx = 32767;\n"
      "        else if (state->buttons[15])\n"
      "            rx = -32767;\n"
      "        if (state->buttons[14])\n"
      "            ry = 32767;\n"
      "        else if (state->buttons[12])\n"
      "            ry = -32767;\n"
      "        state->axes[PORT_PAD_AXIS_Z] = rx;\n"
      "        state->axes[PORT_PAD_AXIS_RZ] = ry;\n"
      "    }\n")

# ---------------------------------------------------------------- fog safety
FOG = "port/linux/renderer/RWMBR/SDK/gl2toes2/ImplEnvMap.cpp"
patch(FOG, '#include <string.h>\n#include "stubbedgl.h"',
      '#include <stdio.h>\n#include <string.h>\n#include "stubbedgl.h"')
patch(FOG,
      'void emu_DistanceFogSetup(GLfloat minDistance, GLfloat maxDistance, GLfloat red, GLfloat green, GLfloat blue)\n{\n',
      r'''void emu_DistanceFogSetup(GLfloat minDistance, GLfloat maxDistance, GLfloat red, GLfloat green, GLfloat blue)
{
    // A fog range that is not a number, or that ends before it starts, fogs the whole screen
    // white. Keep the last good range and say so in the log (a few lines only).
    if (!(maxDistance > minDistance + 1.0f) || !(minDistance > -1.0e6f) || !(maxDistance < 1.0e7f))
    {
        static int badFogLogged = 0;
        if (badFogLogged < 30)
        {
            badFogLogged++;
            fprintf(stderr, "fog: ignored bad range start %f end %f\n", (double)minDistance, (double)maxDistance);
        }
        minDistance = emu_fogdistances[0];
        maxDistance = emu_fogdistances[1];
    }
    if (maxDistance < 150.0f && (emu_fogdistances[0] != minDistance || emu_fogdistances[1] != maxDistance))
    {
        static int shortFogLogged = 0;
        if (shortFogLogged < 30)
        {
            shortFogLogged++;
            fprintf(stderr, "fog: short range start %.1f end %.1f colour %.2f %.2f %.2f\n", (double)minDistance,
                    (double)maxDistance, (double)red, (double)green, (double)blue);
        }
    }
''')

# ------------------------------------------------------------ layout editor
TC = "port/android/app/src/main/java/mu/alma/gtasa/port/TouchControlsView.java"

patch(TC, "        float x, y, r;\n        int pointerId = -1;\n        boolean pressed;\n",
      "        float x, y, r;\n        int pointerId = -1;\n        boolean pressed;\n"
      "        float ox, oy, os = 1f;  // the player's layout: offset as a fraction of the screen, size factor\n")

patch(TC, "        labelPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));\n    }\n",
      "        labelPaint.setTypeface(Typeface.create(Typeface.DEFAULT, Typeface.BOLD));\n        loadLayout();\n    }\n")

patch(TC, '                .setNegativeButton("Close", null)\n                .show();\n    }\n\n    private void showCheatGroup(final int group) {\n',
      r'''                .setPositiveButton("Edit layout", new DialogInterface.OnClickListener() {
                    @Override
                    public void onClick(DialogInterface dialog, int which) {
                        releaseAll();
                        editing = true;
                        relayout();
                        invalidate();
                    }
                })
                .setNegativeButton("Close", null)
                .show();
    }

    private void showCheatGroup(final int group) {
''')

patch(TC, "            c.r = unit * c.nr * scale;\n        }\n    }\n",
      "            c.r = unit * c.nr * scale;\n        }\n        applyUserLayout(w, h);\n    }\n")

patch(TC, "            if (!c.visible(inVehicle, frontend))\n                continue;\n            int accent = accentColor(c);\n",
      "            if (!editing && !c.visible(inVehicle, frontend))\n                continue;\n            int accent = accentColor(c);\n")

patch(TC, "        // a small build tag, so a screenshot shows which controls are running\n",
      "        drawEditor(canvas);\n\n        // a small build tag, so a screenshot shows which controls are running\n")

patch(TC, "    public boolean onTouchEvent(MotionEvent event) {\n",
      "    public boolean onTouchEvent(MotionEvent event) {\n        if (editing)\n            return handleEditTouch(event);\n")

patch(TC, "    // ---- drawing ---------------------------------------------------------\n",
      r'''    // ---- layout editor ---------------------------------------------------
    // Cheats panel -> Edit layout: drag a button to move it, tap it to change its size.
    // The changes are kept per button in the app's preferences.

    private boolean editing;
    private Control editControl;
    private boolean editMoved;
    private float editStartX, editStartY, editLastX, editLastY;
    private final RectF editRect = new RectF();

    private void loadLayout() {
        android.content.SharedPreferences p = getContext().getSharedPreferences("touch_layout", Context.MODE_PRIVATE);
        for (Control c : controls) {
            c.ox = p.getFloat(c.label + ".ox", 0f);
            c.oy = p.getFloat(c.label + ".oy", 0f);
            c.os = p.getFloat(c.label + ".os", 1f);
        }
    }

    private void saveLayout() {
        android.content.SharedPreferences.Editor e =
                getContext().getSharedPreferences("touch_layout", Context.MODE_PRIVATE).edit();
        for (Control c : controls) {
            e.putFloat(c.label + ".ox", c.ox);
            e.putFloat(c.label + ".oy", c.oy);
            e.putFloat(c.label + ".os", c.os);
        }
        e.apply();
    }

    private void resetLayout() {
        for (Control c : controls) {
            c.ox = 0f;
            c.oy = 0f;
            c.os = 1f;
        }
        relayout();
    }

    private void applyUserLayout(int w, int h) {
        for (Control c : controls) {
            c.x += c.ox * w;
            c.y += c.oy * h;
            c.r *= c.os;
        }
    }

    private void relayout() {
        onSizeChanged(getWidth(), getHeight(), getWidth(), getHeight());
    }

    // which = 0: RESET, 1: DONE
    private RectF editButton(int which) {
        float w = getWidth();
        float h = getHeight();
        float cx = w * (which == 0 ? 0.40f : 0.60f);
        float halfW = w * 0.085f;
        float halfH = h * 0.055f;
        editRect.set(cx - halfW, h * 0.50f - halfH, cx + halfW, h * 0.50f + halfH);
        return editRect;
    }

    private Control editHit(float x, float y) {
        Control best = null;
        float bestDistance = 1.3f;
        for (Control c : controls) {
            float d = hitDistance(c, x, y);
            if (d < bestDistance) {
                bestDistance = d;
                best = c;
            }
        }
        return best;
    }

    private boolean handleEditTouch(MotionEvent event) {
        float x = event.getX();
        float y = event.getY();
        switch (event.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                editMoved = false;
                editControl = null;
                editStartX = x;
                editStartY = y;
                editLastX = x;
                editLastY = y;
                if (editButton(0).contains(x, y)) {
                    resetLayout();
                } else if (editButton(1).contains(x, y)) {
                    editing = false;
                    saveLayout();
                } else {
                    editControl = editHit(x, y);
                }
                break;
            case MotionEvent.ACTION_MOVE:
                if (editControl != null) {
                    if (!editMoved && Math.hypot(x - editStartX, y - editStartY) > tapSlop())
                        editMoved = true;
                    if (editMoved) {
                        float w = getWidth();
                        float h = getHeight();
                        editControl.ox += (x - editLastX) / w;
                        editControl.oy += (y - editLastY) / h;
                        editLastX = x;
                        editLastY = y;
                        relayout();
                        // keep the button on the screen
                        if (editControl.x < 0f)
                            editControl.ox += -editControl.x / w;
                        else if (editControl.x > w)
                            editControl.ox -= (editControl.x - w) / w;
                        if (editControl.y < 0f)
                            editControl.oy += -editControl.y / h;
                        else if (editControl.y > h)
                            editControl.oy -= (editControl.y - h) / h;
                        relayout();
                    }
                }
                break;
            case MotionEvent.ACTION_UP:
                if (editControl != null && !editMoved) {
                    float s = editControl.os;
                    editControl.os = s < 0.9f ? 1.0f : (s < 1.1f ? 1.25f : (s < 1.4f ? 1.5f : 0.75f));
                    relayout();
                }
                editControl = null;
                break;
            case MotionEvent.ACTION_CANCEL:
                editControl = null;
                break;
            default:
                break;
        }
        invalidate();
        return true;
    }

    private void drawEditor(Canvas canvas) {
        if (!editing)
            return;
        float w = getWidth();
        float h = getHeight();
        labelPaint.setColor(Color.WHITE);
        labelPaint.setTextSize(Math.max(18f, w * 0.022f));
        canvas.drawText("EDIT LAYOUT: drag a button to move it, tap it to resize", w * 0.5f, h * 0.40f, labelPaint);
        for (int i = 0; i < 2; i++) {
            RectF r = editButton(i);
            fill.setStyle(Paint.Style.FILL);
            fill.setColor(Color.argb(220, 20, 22, 26));
            canvas.drawRoundRect(r, r.height() * 0.5f, r.height() * 0.5f, fill);
            border.setStyle(Paint.Style.STROKE);
            border.setStrokeWidth(3f);
            border.setColor(i == 1 ? 0xFF9BE59B : 0xFFFF9B9B);
            canvas.drawRoundRect(r, r.height() * 0.5f, r.height() * 0.5f, border);
            labelPaint.setColor(Color.WHITE);
            labelPaint.setTextSize(Math.max(18f, w * 0.022f));
            canvas.drawText(i == 0 ? "RESET" : "DONE", r.centerX(), r.centerY() + labelPaint.getTextSize() * 0.35f,
                    labelPaint);
        }
    }

    // ---- drawing ---------------------------------------------------------
''')
print("extra patches applied OK")

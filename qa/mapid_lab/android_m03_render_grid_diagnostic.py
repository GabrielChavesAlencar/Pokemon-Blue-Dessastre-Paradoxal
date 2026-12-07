"""Add one read-only framebuffer comparison in the disposable trace runner."""
import os
from pathlib import Path

ROOT = Path(__file__).parent
def edit(path, edits):
    src = (ROOT / path).read_bytes()
    for anchor, inserted in edits:
        anchor, inserted = anchor.encode(), inserted.encode()
        if src.count(anchor) != 1 or inserted in src:
            raise ValueError(f"unexpected diagnostic anchor in {path}")
        src = src.replace(anchor, inserted, 1)
    (ROOT / path).write_bytes(src)


RB_HELPER = r'''
  def self.pixels
    BlueMapIDAndroidProfile.slot!
    root = BlueMapIDAndroidProfile::ROOT
    return unless File.basename(root) == ROOT_NAME
    image = nil
    summary = "unsupported"
    if Graphics.respond_to?(:snap_to_bitmap)
      begin
        image = Graphics.snap_to_bitmap
        if image && image.width > 0 && image.height > 0
          dark = 0
          red = 0
          slate = 0
          bright = 0
          24.times do |y|
            24.times do |x|
              c = image.get_pixel((2*x+1)*image.width/48, (2*y+1)*image.height/48)
              r, g, b = c.red, c.green, c.blue
              dark += 1 if [r,g,b].max <= 8
              red += 1 if r >= 65 && r >= g + 24 && r >= b + 18
              slate += 1 if b >= 46 && b >= r + 8 && g >= 35
              bright += 1 if [r,g,b].min >= 160
            end
          end
          brightness = Graphics.respond_to?(:brightness) ? Graphics.brightness.to_i : -1
          summary = [image.width, image.height, dark, red, slate, bright, brightness].join(",")
        end
      rescue StandardError
        summary = "capture_error"
      ensure
        image.dispose if image && !image.disposed?
      end
    end
    path = File.join(root, "qa-m03-title-#{TOKEN}-render.txt")
    File.open(path, File::WRONLY | File::CREAT | File::EXCL, 0600) do |f|
      f.write("M03_QA_RENDER #{TOKEN} #{Process.pid} #{summary}\n")
    end
  rescue StandardError
    nil
  end

'''

HOST_FRAMES = '''
                                if os.getenv("M03_DISPOSABLE_TITLE_TRACE_TOKEN"):
                                    from PIL import Image
                                    from io import BytesIO
                                    with Image.open(BytesIO(frame)) as shot:
                                        if not 32 <= shot.width <= 4096 or not 32 <= shot.height <= 4096:
                                            raise ValueError("unexpected diagnostic image dimensions")
                                        rgb = shot.convert("RGB")
                                        w, h = rgb.size
                                        def summary(box):
                                            x0,y0,x1,y1 = box
                                            px = [rgb.getpixel((x0+(2*x+1)*(x1-x0)//48, y0+(2*y+1)*(y1-y0)//48))
                                                  for y in range(24) for x in range(24)]
                                            return {"dark": sum(max(c)<=8 for c in px),
                                                    "red": sum(r>=65 and r>=g+24 and r>=b+18 for r,g,b in px),
                                                    "slate": sum(b>=46 and b>=r+8 and g>=35 for r,g,b in px),
                                                    "bright": sum(min(c)>=160 for c in px)}
                                        print("M03_QA_ANDROID_DISPLAY_GRID " + json.dumps({
                                            "tick": i-confirm_iteration, "size": [w,h], "samples_per_grid":576,
                                            "full": summary((0,0,w,h)),
                                            "center": summary((w//5,h//5,w-w//5,h-h//5)),
                                        }, sort_keys=True), flush=True)
'''

HOST_RECEIPT = '''
            receipt = ("/storage/emulated/0/Download/" + root_name +
                       "/qa-m03-title-" + trace_token + "-render.txt")
            if "menu_panels" in milestones:
                cmd("shell", "test", "-f", receipt)
                cmd("shell", "test", "!", "-L", receipt)
                need(int(cmd("shell", "stat", "-c", "%s", receipt)) <= 160,
                     "unbounded render diagnostic")
                render = re.fullmatch(r"M03_QA_RENDER " + trace_token +
                                      r" ([1-9][0-9]{0,8}) (unsupported|capture_error|[0-9,-]{11,60})",
                                      cmd("shell", "cat", receipt))
                need(render is not None and render[1] in pids,
                     "pixel receipt not bound to same menu process")
                answer = render[2]
                if answer not in {"unsupported", "capture_error"}:
                    w,h,dark,red,slate,bright,brightness = map(int,answer.split(","))
                    need(32<=w<=4096 and 32<=h<=4096 and
                         all(0<=n<=576 for n in (dark,red,slate,bright)) and
                         -1<=brightness<=255, "out-of-range engine render grid")
                    answer = {"size":[w,h], "samples":576, "dark":dark, "red":red,
                              "slate":slate, "bright":bright, "brightness":brightness}
                print("M03_QA_ENGINE_RENDER_GRID " + json.dumps(answer, sort_keys=True), flush=True)
'''

def main():
    if not (os.getenv("GITHUB_ACTIONS") == "true" and
            os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
            os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-m03-source-bootstrap" and
            os.getenv("M03_DIAGNOSTIC_RENDER_GRID") == "yes"):
        raise ValueError("requires the isolated Linux QA runner")
    before = "  def self.note(stage)\n"
    emitted = '            BlueM03QATitleTrace.note("menu_panels")\n'
    edit("android_m03_title_trace.py", [
        (before, RB_HELPER + before),
        (emitted, '            BlueM03QATitleTrace.pixels\n' + emitted),
    ])
    before_frame = '                                print("M03_JOIPLAY_AFTER_TITLE_CONFIRM " + json.dumps({'
    before_summary = '        # Neither a resumed component nor a frame digest establishes gameplay/menu.'
    edit("android_m03_guest_observe_joiplay.py", [
        (before_frame, HOST_FRAMES.rstrip() + "\n" + before_frame),
        (before_summary, HOST_RECEIPT.rstrip() + "\n" + before_summary),
    ])
    print("M03_QA_RENDER_PROBE_READY no_images_saved=true no_release_changes=true")


if __name__ == "__main__":
    main()

//! Writes a clip with the program ffmpeg.

use std::path::Path;
use std::process::Command;

use super::{Clip, Coding, File};

/// The size a frame is painted at before ffmpeg makes it as large as the
/// clip is, each pixel a block.
const PAINTED: (usize, usize) = (128, 96);

impl Clip {
    /// Writes the clip to `path`, in the kind of file it is. The frames are
    /// handed over in a file and not on a pipe, whose end a program that
    /// another test starts at the same moment could hold open.
    pub(super) fn convert(&self, path: &Path) {
        let mut painted = self.clone();
        (painted.width, painted.height) = PAINTED;
        let size = PAINTED.0 * PAINTED.1 * 4;
        let mut frames = vec![0; size * self.frames()];
        for (number, frame) in frames.chunks_exact_mut(size).enumerate() {
            painted.paint(number, frame);
        }
        let raw = File::new(&format!("{}.raw", path.file_name().unwrap().display()));
        std::fs::write(raw.path(), frames).unwrap();

        let (vp8, alpha) = (matches!(self.coding, Coding::Vp8 | Coding::Vp8WithAlpha), self.keeps_alpha());
        // Frame after frame at the first one's length, and from each that is
        // longer or shorter than that on, by as much more or less.
        let step = self.times[1] - self.times[0];
        let mut times = format!("N*{step}");
        for (frame, pair) in self.times.windows(2).enumerate().filter(|(_, pair)| pair[1] - pair[0] != step) {
            times += &format!("+gt(N,{frame})*{}", pair[1] - pair[0] - step);
        }
        let filter = format!(
            "settb=1/{},setpts='{times}',scale={}:{}:flags=neighbor:out_color_matrix=bt709:out_range=tv,format={},setsar={}/{}",
            self.clock,
            self.width,
            self.height,
            if alpha { "yuva420p" } else { "yuv420p" },
            self.pixel.0,
            self.pixel.1,
        );
        let mut command = Command::new("ffmpeg");
        command.args(["-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba"]);
        command.args(["-s", &format!("{}x{}", PAINTED.0, PAINTED.1)]);
        command.args(["-framerate", &format!("{}/{}", self.clock, step)]);
        command.arg("-i").arg(raw.path());
        if self.sound {
            let length = self.time(self.frames()).to_string();
            command.args(["-f", "lavfi", "-t", &length, "-i", "anullsrc=r=48000:cl=mono", "-c:a", "libopus"]);
        }
        command.args(["-vf", &filter, "-fps_mode", "passthrough", "-g", &self.apart.unwrap_or(45).to_string()]);
        command.args(["-c:v", if vp8 { "libvpx" } else { "libvpx-vp9" }]);
        command.args(["-deadline", "realtime", "-cpu-used", "8", "-crf", "4", "-b:v", if vp8 { "20M" } else { "0" }]);
        command.args(["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]);
        if alpha {
            command.args(["-auto-alt-ref", "0"]);
        }
        let status = command.arg(path).status().unwrap();
        assert!(status.success(), "ffmpeg wrote no clip: {status}");
    }
}

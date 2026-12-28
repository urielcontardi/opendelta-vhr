import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setBrowserExecutable("/usr/bin/google-chrome");
Config.setChromeMode("chrome-for-testing");

// AMD Radeon RX 580 (Mesa radeonsi/EGL on Linux) GPU compositing
Config.setChromiumOpenGlRenderer("angle-egl");

// Software libx264 encoding (avoid NVENC failure on AMD Linux hosts)
Config.setHardwareAcceleration("disable");

declare const __APP_VERSION__: string;

const UNKNOWN_VERSION = "dev";

export const APP_VERSION: string = typeof __APP_VERSION__ === "string" ? __APP_VERSION__ : UNKNOWN_VERSION;

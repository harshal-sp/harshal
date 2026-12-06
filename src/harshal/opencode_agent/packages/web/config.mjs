const stage = process.env.SST_STAGE || "dev"

export default {
  url: stage === "production" ? "https://harshal.ai" : `https://${stage}.harshal.ai`,
  console: stage === "production" ? "https://harshal.ai/auth" : `https://${stage}.harshal.ai/auth`,
  email: "help@anoma.ly",
  socialCard: "https://social-cards.sst.dev",
  github: "https://github.com/anomalyco/harshal",
  discord: "https://harshal.ai/discord",
  headerLinks: [
    { name: "app.header.home", url: "/" },
    { name: "app.header.docs", url: "/docs/" },
  ],
}

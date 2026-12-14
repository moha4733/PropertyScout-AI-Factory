ARG NODE_BASE=node:24.22.3-alpine
FROM ${NODE_BASE}
COPY proxy.mjs /proxy.mjs
USER 1000:1000
HEALTHCHECK --interval=5s --timeout=2s CMD ["node", "-e", "require('node:net').connect(8080,'172.30.245.2').on('connect',()=>process.exit(0)).on('error',()=>process.exit(1))"]
ENTRYPOINT ["node", "/proxy.mjs"]

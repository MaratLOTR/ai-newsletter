FROM node:24-bookworm-slim@sha256:01d566e8d94d8c619591d78652babfccd3c6992a3dffa9ed5ab39e11cf6c70e9

WORKDIR /app
ENV NODE_ENV=production HOME=/tmp
COPY package.json ./
RUN npm install --ignore-scripts --no-package-lock --no-audit --no-fund \
    && npm cache clean --force
COPY fonts ./fonts
COPY *.mjs *.md ./
USER node
CMD ["node", "render.mjs"]

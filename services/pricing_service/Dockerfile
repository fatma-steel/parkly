FROM node:26-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev
COPY proto ./proto
COPY src ./src
EXPOSE 50051
CMD ["node", "src/index.js"]
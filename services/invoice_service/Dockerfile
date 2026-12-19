FROM node:26-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install --omit=dev
COPY wsdl ./wsdl
COPY src ./src
EXPOSE 8009
CMD ["node", "src/index.js"]
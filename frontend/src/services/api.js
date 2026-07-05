import axios from "axios";

export const API = axios.create({
    baseURL: "http://127.0.0.1:5000"
});

export const getRoles = () => API.get("/roles");

export const getRecommendation = (studentData) =>
    API.post("/recommend", studentData);
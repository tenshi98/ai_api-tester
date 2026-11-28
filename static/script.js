/**
 * @file Lógica de la interfaz de AI API Tester.
 */

"use strict";

const form = document.getElementById("api-form");
const output = document.getElementById("output");
const submitButton = document.getElementById("submit-button");

function setOutput(text) {
    output.textContent = text;
}

function showError(message) {
    output.textContent = "Error: " + message;
}

async function readError(response) {
    const data = await response.json().catch(() => ({}));
    return data.detail || "Failed to process the request.";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const formData = new FormData(form);

    for (const [key, value] of [...formData.entries()]) {
        if (typeof value === "string" && value.trim() === "") {
            formData.delete(key);
        }
    }

    submitButton.disabled = true;
    setOutput("Probando la API...");

    try {
        const response = await fetch("/test_api/", { method: "POST", body: formData });
        if (!response.ok) {
            showError(await readError(response));
            return;
        }
        const data = await response.json();
        setOutput(
            "Código de estado: " + data.status_code + "\n" +
            "Tiempo de respuesta: " + data.response_time_ms + " ms\n\n" +
            "Validación:\n" + data.validation
        );
    } catch (error) {
        showError("Failed to process the request.");
    } finally {
        submitButton.disabled = false;
    }
});

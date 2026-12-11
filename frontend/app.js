const API_BASE = "https://novaflix-api.onrender.com";
const CHUNK_SIZE = 8 * 1024 * 1024;

const fileInput = document.getElementById("videoFile");
const uploadBtn = document.getElementById("uploadBtn");
const fileInfo = document.getElementById("fileInfo");
const progressBar = document.getElementById("progressBar");
const progressText = document.getElementById("progressText");
const result = document.getElementById("result");

let selectedFile = null;
let uploading = false;

function formatSize(bytes) {
    return (bytes / (1024 * 1024)).toFixed(2) + " MB";
}

function updateProgress(percent, message) {
    progressBar.style.width = percent + "%";
    progressText.textContent = message;
}

fileInput.addEventListener("change", () => {
    selectedFile = fileInput.files[0];

    if (!selectedFile) return;

    fileInfo.textContent =
        `${selectedFile.name}  ${formatSize(selectedFile.size)}`;

    uploadBtn.disabled = false;
    result.textContent = "";
});

async function api(path, options = {}) {
    const response = await fetch(API_BASE + path, options);

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.detail?.message ||
            data.detail ||
            `Server error: ${response.status}`
        );
    }

    return data;
}

async function startUpload(file) {
    const totalChunks = Math.ceil(file.size / CHUNK_SIZE);

    const init = await api("/api/uploads/init", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            filename: file.name,
            total_size: file.size,
            total_chunks: totalChunks
        })
    });

    return init.upload_id;
}

async function sendChunk(uploadId, index, file) {
    const start = index * CHUNK_SIZE;
    const end = Math.min(start + CHUNK_SIZE, file.size);

    const chunk = file.slice(start, end);

    return api(
        `/api/uploads/${uploadId}/chunks/${index}`,
        {
            method: "PUT",
            headers: {
                "Content-Type": "application/octet-stream"
            },
            body: chunk
        }
    );
}

async function uploadMovie() {
    if (!selectedFile || uploading) return;

    uploading = true;
    uploadBtn.disabled = true;
    result.textContent = "";

    const file = selectedFile;
    const storageKey = "novaflix_upload_" + file.name + "_" + file.size;

    try {
        let saved = JSON.parse(
            localStorage.getItem(storageKey) || "null"
        );

        let uploadId;

        if (saved) {
            uploadId = saved.uploadId;

            const status = await api(
                `/api/uploads/${uploadId}`
            );

            if (status.status !== "uploading") {
                throw new Error("Saved upload session is not active.");
            }

            if (
                status.filename !== file.name ||
                status.total_size !== file.size
            ) {
                throw new Error("Selected file does not match saved upload.");
            }

            updateProgress(0, "Resuming upload...");
        } else {
            updateProgress(0, "Creating upload session...");

            uploadId = await startUpload(file);

            localStorage.setItem(
                storageKey,
                JSON.stringify({ uploadId })
            );
        }

        const status = await api(
            `/api/uploads/${uploadId}`
        );

        // This uploader sends chunks sequentially.
        // Therefore received_chunks represents the completed prefix.
        const totalChunks = status.total_chunks;
        const received = new Set(status.received_indices || []);

        if (received.size > totalChunks) {
            throw new Error("Invalid upload progress.");
        }

        let completed = received.size;

        for (let i = 0; i < totalChunks; i++) {
            if (received.has(i)) continue;

            updateProgress(
                Math.round((completed / totalChunks) * 100),
                `Uploading chunk ${i + 1} / ${totalChunks}`
            );

            await sendChunk(uploadId, i, file);

            completed++;

            const percent = Math.round(
                (completed / totalChunks) * 100
            );

            updateProgress(
                percent,
                `Uploading... ${percent}%`
            );
        }

        updateProgress(99, "Merging video...");

        const finalResult = await api(
            `/api/uploads/${uploadId}/complete`,
            { method: "POST" }
        );

        localStorage.removeItem(storageKey);

        updateProgress(100, "Upload completed!");

        result.textContent =
            `Success! ${finalResult.filename} uploaded.`;

        result.dataset.uploadId = uploadId;

    } catch (error) {
        progressText.textContent = "Upload paused / failed";
        result.textContent = error.message;

    } finally {
        uploading = false;
        uploadBtn.disabled = !selectedFile;
    }
}

uploadBtn.addEventListener("click", uploadMovie);

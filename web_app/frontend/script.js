const resumeFile = document.querySelector("#resume-file");
const selectedFile = document.querySelector("#selected-file");
const parseButton = document.querySelector("#parse-button");
const parseStatus = document.querySelector("#parse-status");
const saveButton = document.querySelector("#save-button");
const saveStatus = document.querySelector("#save-status");
const form = document.querySelector("#candidate-form");

let parsedData = {};

function setStatus(element, message, type = "") {
    element.textContent = message;
    element.className = `status${type ? ` ${type}` : ""}`;
}

function setLoading(button, element, loading, loadingText) {
    button.disabled = loading;
    if (loading) {
        setStatus(element, loadingText, "loading");
    }
}

resumeFile.addEventListener("change", () => {
    selectedFile.textContent = resumeFile.files.length
        ? resumeFile.files[0].name
        : "Choose a PDF, DOCX, or image resume";
});

parseButton.addEventListener("click", async () => {
    if (!resumeFile.files.length) {
        setStatus(parseStatus, "Please select a resume first.", "error");
        return;
    }

    const formData = new FormData();
    formData.append("file", resumeFile.files[0]);
    setLoading(parseButton, parseStatus, true, "Parsing resume...");

    try {
        const response = await fetch("/api/parse-resume", {
            method: "POST",
            body: formData,
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Resume parsing failed.");
        }

        parsedData = data;
        populateForm(data);
        setStatus(parseStatus, "Resume parsed successfully.", "success");
    } catch (error) {
        setStatus(parseStatus, error.message, "error");
    } finally {
        setLoading(parseButton, parseStatus, false, "");
    }
});

function populateForm(data) {
    const fields = [
        "name",
        "address",
        "email",
        "github",
        "linkedin",
        "education",
        "technical_skills",
        "experience",
    ];

    fields.forEach((field) => {
        document.querySelector(`#${field}`).value =
            typeof data[field] === "string" ? data[field] : "";
    });

    document.querySelector("#phone_numbers").value =
        Array.isArray(data.phone_numbers)
            ? data.phone_numbers.join("\n")
            : "";

    if (Array.isArray(data.work_experience) && data.work_experience.length) {
        document.querySelector("#experience").value = data.work_experience
            .map((item) => {
                const heading = [
                    item.job_title,
                    item.company_name,
                    item.employment_dates,
                    item.duration == null ? "" : `${item.duration} years`,
                ].filter(Boolean).join(" | ");
                const details = [
                    heading,
                    item.description,
                    item.additional_details,
                ].filter(Boolean).join("\n");
                return details;
            })
            .join("\n\n");
    }
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const phoneNumbers = document.querySelector("#phone_numbers").value
        .split(/\r?\n/)
        .map((value) => value.trim())
        .filter(Boolean);

    const candidate = {
        file_name: parsedData.file_name || resumeFile.files[0]?.name || "",
        name: document.querySelector("#name").value.trim(),
        phone_numbers: phoneNumbers,
        address: document.querySelector("#address").value.trim(),
        email: document.querySelector("#email").value.trim(),
        github: document.querySelector("#github").value.trim(),
        linkedin: document.querySelector("#linkedin").value.trim(),
        education: document.querySelector("#education").value.trim(),
        technical_skills: document.querySelector("#technical_skills").value.trim(),
        experience: document.querySelector("#experience").value.trim(),
        work_experience: parsedData.work_experience || [],
        extraction_metadata: {
            file_type: parsedData.file_type || null,
            extraction: parsedData.extraction || {},
            sections: parsedData.sections || {},
            validation: parsedData.validation || {},
            total_sections: parsedData.total_sections || 0,
            average_confidence: parsedData.average_confidence || 0,
        },
    };

    setLoading(saveButton, saveStatus, true, "Saving candidate...");

    try {
        const response = await fetch("/api/save-candidate", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(candidate),
        });
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.detail || "Candidate could not be saved.");
        }

        setStatus(
            saveStatus,
            `Candidate saved successfully. ID: ${data.candidate_id}`,
            "success",
        );
    } catch (error) {
        setStatus(saveStatus, error.message, "error");
    } finally {
        setLoading(saveButton, saveStatus, false, "");
    }
});

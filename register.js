async function registerUser() {

    const inputs = document.querySelectorAll("input");

    const first_name = inputs[0].value;
    const last_name = inputs[1].value;
    const email = inputs[2].value;
    const password = inputs[3].value;

    const college_name = document.getElementById("college_name").value;
    const degree = document.getElementById("degree").value;
    const education_start = document.getElementById("education_start").value;
    const education_end = document.getElementById("education_end").value;
    const education_description = document.getElementById("education_description").value;

    const skills_offer = document.querySelectorAll(".skill-input")[0].value;
    const skills_want = document.querySelectorAll(".skill-input")[1].value;

    const response = await fetch("/api/register", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            first_name,
            last_name,
            email,
            password,
            skills_offer,
            skills_want,

            // ✅ Education
            college_name,
            degree,
            education_start,
            education_end,
            education_description
        })
    });

    const data = await response.json();
    alert(data.message);

    if(response.status === 200){
        window.location.href = "/";
    }
}
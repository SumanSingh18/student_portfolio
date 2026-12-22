// LOGIN FORM VALIDATION
document.querySelector(".login-form").addEventListener("submit", function(e) {
    const email = document.getElementById("log-email").value.trim();
    const password = document.getElementById("log-pass").value.trim();

    // Check if fields are empty
    if (email === "" || password === "") {
        e.preventDefault(); // ✅ only block if validation fails
        alert("Please enter both Email and Password");
        return;
    }
    // ✅ if valid, do nothing — form submits normally to Flask
});


// CERTIFICATE UPLOAD FUNCTION
function uploadCertificates(){

    const cert10 = document.getElementById("cert10").files[0];
    const cert12 = document.getElementById("cert12").files[0];

    if(!cert10 || !cert12){
        alert("Please upload both certificates");
        return;
    }

    alert("Certificates uploaded successfully (demo)");

}

// PASSWORD TOGGLE
function togglePassword(fieldId, icon) {
    const field = document.getElementById(fieldId);
    if (field.type === "password") {
        field.type = "text";
        icon.classList.replace("fa-eye", "fa-eye-slash");
    } else {
        field.type = "password";
        icon.classList.replace("fa-eye-slash", "fa-eye");
    }
}

async function register() {
    const emailInput = document.getElementById("emailInput");
    const passwordInput = document.getElementById("passwordInput");
    var email = emailInput.value ?? "";
    var password = passwordInput.value ?? "";
    console.log(`email=${email} password=${password}`);
    const response = await fetch("/registration", {
        method : "POST",
        headers : {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({"email": email, "password": password})
    })

    if (response.ok) {
        window.location.href = "../admin";
    } else {
        var data = await response.json();
        if ("login_error" in data) {
            const oldError = emailInput.nextElementSibling;
            if (oldError && oldError.classList.contains("error-text")) oldError.remove();
            emailInput.insertAdjacentHTML("afterend", `<p class='error-text'>${data.login_error}</p>`);
        }
        if ("password_error" in data) {
            const oldError = passwordInput.nextElementSibling;
            if (oldError && oldError.classList.contains("error-text")) oldError.remove();
            passwordInput.insertAdjacentHTML("afterend", `<p class='error-text'>${data.login_error}</p>`);
        }
    }
}
async function login() {
    const loginInput = document.getElementById("loginInput");
    const passwordInput = document.getElementById("passwordInput");
    var login = loginInput.value ?? "";
    var password = passwordInput.value ?? "";
    console.log(`login=${login} password=${password}`);
    const response = await fetch("./", {
        method : "POST",
        headers : {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({"login": login, "password": password})
    })

    if (response.ok) {
        window.location.href = "../admin";
    } else {
        var data = await response.json();
        if ("error" in data) {
            const oldError = passwordInput.nextElementSibling;
            if (oldError && oldError.classList.contains("error-text")) oldError.remove();
            passwordInput.insertAdjacentHTML("afterend", `<p class='error-text'>${data.error}</p>`);
        }
    }
}
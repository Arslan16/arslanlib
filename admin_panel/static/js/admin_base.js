function openModal(innerHTML, tableName) {
    const modalBackground = document.getElementsByClassName("modalBackground")[0];
    const modalClose = document.getElementsByClassName("modalClose")[0];
    const modalWindow = document.getElementsByClassName("modalWindow")[0];
    // делаем модальное окно видимым
    modalBackground.style.display = "block";
    modalWindow.innerHTML = innerHTML;
    modalWindow.tableName = tableName;
    // нажатие на крестик закрытия модального окна
    modalClose.addEventListener("click", function () {
        modalBackground.style.display = "none";
    });
    modalBackground.addEventListener("click", function (event) {
        if (event.target === modalBackground) {
            modalBackground.style.display = "none";
        }
    });
}

async function openModalToCreateRow(tableName) {
    const response = await fetch("./get_modal_to_create_row", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"tablename": tableName})
    });

    if (response.ok) {
        openModal(await response.text(), tableName)
    } else {
        console.log(await response.text());
    }
};


async function openModalToSaveRow(rowId, tableName) {
    console.log(`openModalToSaveRow ${rowId} ${tableName}`)
    const response = await fetch("./get_table_row", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"id": rowId, "tablename": tableName})
    });

    if (response.ok) {
        openModal(await response.text(), tableName)
    } else {
        console.log(response.text());
    }
};


async function fillTable(tableName) {
    const tablePlaceHolder = document.getElementById("tablePlaceHolder");
    const response = await fetch("./get_table_data", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({"tablename": tableName})
    });

    if (response.ok) {
        tablePlaceHolder.innerHTML = await response.text();
    } else {
        const response_json = await response.json();
        window.location.href = response_json.redirect;
    }
}

async function export_tabledata(tableName) {
    // Отправляем запрос на бэк admin.download :
    console.log(`Отправляемое имя таблицы: ${tableName}`)
    const response = await fetch("./excel_export", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({"tablename": tableName})
    });
    if (response.ok) {
        const fileName = `${tableName}.xlsx`;
        const blob = await response.blob();
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = fileName;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    } else {
        alert("Ошибка загрузки файла");
    }
};

async function pageSelectOnChange(event, tableName) {
    const tablePlaceHolder = document.getElementById("tablePlaceHolder");
    const perPageSelector = document.getElementById("per-page-select");
    const response = await fetch("./get_table_data", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(
            {
                "tablename": tableName,
                "page": event.value,
                "per_page": perPageSelector.value
            }
        )
    });

    if (response.ok) {
        tablePlaceHolder.innerHTML = await response.text();
    } else {
        console.log(response.text());
    }
}

async function paginationSelectOnChange(event, tableName) {
    const tablePlaceHolder = document.getElementById("tablePlaceHolder");
    const response = await fetch("./get_table_data", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify(
            {
                "tablename": tableName,
                "per_page": event.value
            }
        )
    });

    if (response.ok) {
        tablePlaceHolder.innerHTML = await response.text();
    } else {
        console.log(response.text());
    }
}

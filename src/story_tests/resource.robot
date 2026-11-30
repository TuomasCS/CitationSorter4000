*** Settings ***
Library  Browser

*** Variables ***
${SERVER}           localhost:5000
${DELAY}            500ms
${HOME_URL}         http://${SERVER}
${RESET_URL}        http://${SERVER}/reset_db
${CREATE_URL}       http://${SERVER}/create
${CREATE_DOI_URL}   http://${SERVER}/create/doi
${EXPORT_URL}       http://${SERVER}/export-all
${BROWSER}          chromium
${HEADLESS}         false

*** Keywords ***
Open And Configure Browser
    IF  $HEADLESS == 'true'
        New Browser  browser=${BROWSER}  headless=True
    ELSE
        New Browser  browser=${BROWSER}  headless=False  slowMo=${DELAY}
    END
    New Context
    New Page  about:blank

Reset Todos
    Go To  ${RESET_URL}

Go To Create Page
    Go To    ${CREATE_URL}
    Wait For Elements State    form    visible

Go To Home Page
    Go To    ${HOME_URL}

Go To DOI Page
    Go To    ${CREATE_DOI_URL}

Go To Export Page
    Go To    ${EXPORT_URL}
*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Variables ***
${EDITED_BOOK_TITLE}     Clean Code Updated
${EDITED_BOOK_AUTHOR}    Martin, Robert C.

*** Test Cases ***
Editing A Reference Title Updates The Reference
    Add Book Reference
    Open Book Reference Edit Page

    Fill In Form  name  ${EDITED_BOOK_TITLE}
    Submit Form

    Page Should Contain Text  ${EDITED_BOOK_TITLE}

Editing A Reference Author Updates The Reference
    Add Book Reference
    Open Book Reference Edit Page

    Fill In Form  author  ${EDITED_BOOK_AUTHOR}
    Submit Form

    Page Should Contain Text  ${EDITED_BOOK_AUTHOR}

Cancelling An Edit Keeps The Original Reference
    Add Book Reference
    Open Book Reference Edit Page

    Fill In Form  name  ${EDITED_BOOK_TITLE}
    Click  text=Cancel

    Page Should Contain Text  ${BOOK_TITLE}
    Page Should Not Contain Text  ${EDITED_BOOK_TITLE}

*** Keywords ***
Add Book Reference
    Go To Create Page
    Select Options By  id=reference_type  text  ${BOOK_TYPE}
    Fill In Form  name  ${BOOK_TITLE}
    Fill In Form  author  ${BOOK_AUTHOR}
    Fill In Form  publish_year  ${BOOK_YEAR}
    Fill In Form  publisher  ${BOOK_PUBLISHER}
    Submit Form

Open Book Reference Edit Page
    Go To Home Page
    Click  text=${BOOK_TITLE}
    Click  text=Edit reference
    Wait For Elements State  text=Edit reference  visible

Page Should Not Contain Text
    [Arguments]  ${text}
    ${page_text}=  Get Text  body
    Should Not Contain  ${page_text}  ${text}

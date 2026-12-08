*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Deleting A Reference Removes It From The Home Page
    Add Book Reference
    Open Book Reference

    Handle Future Dialogs  action=accept
    Click  button[type="submit"]

    Page Should Contain Text  Reference has been hidden and can still be recovered
    Page Should Not Contain Text  ${BOOK_TITLE}

Deleting One Reference Keeps Other References
    Add Book Reference
    Add Article Reference
    Open Book Reference

    Handle Future Dialogs  action=accept
    Click  button[type="submit"]

    Page Should Contain Text  ${ARTICLE_TITLE}
    Page Should Not Contain Text  ${BOOK_TITLE}

*** Keywords ***
Add Book Reference
    Go To Create Page
    Select Options By  id=reference_type  text  ${BOOK_TYPE}
    Fill In Form  name  ${BOOK_TITLE}
    Fill In Form  author  ${BOOK_AUTHOR}
    Fill In Form  publish_year  ${BOOK_YEAR}
    Fill In Form  publisher  ${BOOK_PUBLISHER}
    Submit Form

Add Article Reference
    Go To Create Page
    Select Options By  id=reference_type  text  Article
    Fill In Form  name  ${ARTICLE_TITLE}
    Fill In Form  author  ${ARTICLE_AUTHOR}
    Fill In Form  publish_year  ${ARTICLE_YEAR}
    Fill In Form  volume  ${ARTICLE_VOLUME}
    Fill In Form  pages  ${ARTICLE_PAGES}
    Submit Form

Open Book Reference
    Go To Home Page
    Click  text=${BOOK_TITLE}
    Wait For Elements State  text=Delete reference  visible

Page Should Not Contain Text
    [Arguments]  ${text}
    ${page_text}=  Get Text  body
    Should Not Contain  ${page_text}  ${text}

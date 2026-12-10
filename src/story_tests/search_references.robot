*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Searching By Title Filters References
    Add Book Reference
    Add Article Reference
    Go To Home Page

    Search For  Clean

    Page Should Contain Text  ${BOOK_TITLE}
    Page Should Not Contain Text  ${ARTICLE_TITLE}

Searching By Author Filters References
    Add Book Reference
    Add Article Reference
    Go To Home Page

    Search For  Titus

    Page Should Contain Text  ${ARTICLE_TITLE}
    Page Should Not Contain Text  ${BOOK_TITLE}

Multiple Search Terms Match Across Reference Fields
    Add Book Reference
    Add Article Reference
    Go To Home Page

    Search For  Clean Robert

    Page Should Contain Text  ${BOOK_TITLE}
    Page Should Not Contain Text  ${ARTICLE_TITLE}

Searching With No Matches Shows An Empty Result
    Add Book Reference
    Go To Home Page

    Search For  Titus

    Page Should Contain Text  No references match your search.
    Page Should Not Contain Text  ${BOOK_TITLE}

*** Keywords ***
Search For
    [Arguments]  ${search_query}
    Fill In Form  search  ${search_query}
    Click  css=.selection button:first-of-type
    Wait For Load State  networkidle

Page Should Not Contain Text
    [Arguments]  ${text}
    ${page_text}=  Get Text  body
    Should Not Contain  ${page_text}  ${text}

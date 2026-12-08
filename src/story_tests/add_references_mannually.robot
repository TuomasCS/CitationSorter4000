*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Add A Book To The System
    Go To Create Page
    Fill Book Reference Form
    Submit Form
    The Reference List Should Include  ${BOOK_TITLE}

Add An Article To The System
    Go To Create Page
    Fill Article Reference Form
    Submit Form
    The Reference List Should Include  ${ARTICLE_TITLE}

*** Keywords ***
Fill Book Reference Form
    Select Options By    id=reference_type    text    ${BOOK_TYPE}
    Fill Text    input[name="name"]            ${BOOK_TITLE}
    Fill Text    input[name="author"]          ${BOOK_AUTHOR}
    Fill Text    input[name="publish_year"]    ${BOOK_YEAR}
    Fill Text    input[name="publisher"]       ${BOOK_PUBLISHER}

Fill Article Reference Form
    Select Options By    id=reference_type    text    Article
    Fill Text    input[name="name"]            ${ARTICLE_TITLE}
    Fill Text    input[name="author"]          ${ARTICLE_AUTHOR}
    Fill Text    input[name="publish_year"]    ${ARTICLE_YEAR}
    Fill Text    input[name="volume"]          ${ARTICLE_VOLUME}
    Fill Text    input[name="pages"]           ${ARTICLE_PAGES}
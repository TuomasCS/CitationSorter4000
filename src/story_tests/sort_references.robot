*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
References Can Be Sorted By Author
    Add Book Reference
    Add Article Reference
    Go To Home Page

    Select Option To Sort By  author_asc

    First Reference Should Be  ${BOOK_TITLE}

    Select Option To Sort By  author_desc

    First Reference Should Be  ${ARTICLE_TITLE}

References Can Be Sorted By Year
    Add Book Reference
    Add Article Reference
    Go To Home Page

    Select Option To Sort By  year_asc
    First Reference Should Be  ${BOOK_TITLE}

    Select Option To Sort By  year_desc
    First Reference Should Be  ${ARTICLE_TITLE}

*** Keywords ***
First Reference Should Be
    [Arguments]  ${expected_title}
    ${first_title}=  Get Text  css=.item a >> nth=0
    Should Be Equal  ${first_title}  ${expected_title}

Select Option To Sort By
    [Arguments]  ${sort_option}
    Select Options By  id=sort  value  ${sort_option}
    Click  css=.selection button[type="submit"] >> nth=1
    Wait For Load State  networkidle
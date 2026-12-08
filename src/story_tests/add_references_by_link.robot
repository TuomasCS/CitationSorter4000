*** Settings ***
Resource  resource.robot
Suite Setup  Open And Configure Browser
Suite Teardown  Close Browser
Test Setup  Reset Todos

*** Test Cases ***
Input Link Leads To Prefilled Form
    Go To Create By Link Page
    Fill In Valid Link Value
    Submit Form
    Page Should Be Open With Title  Add reference
    DOI Reference Fields Should Be Prefilled

Adding An Article To The System Using Link
    Go To Create By Link Page
    Fill In Valid Link Value
    Submit Form
    Submit Form
    The Reference List Should Include  ${DOI_REFERENCE_TITLE}

Input Invalid Link Leads To Error
    Go To Create By Link Page
    Fill In Invalid Link Value
    Submit Form
    Page Should Be Open With Title  Add reference by link
    Page Should Contain Text  Enter a valid HTTP or HTTPS link containing a DOI.

*** Keywords ***
Fill In Valid Link Value
    Fill In Form  link  ${LINK}

Fill In Invalid Link Value
    Fill In Form  link  https://example.org/article/no-doi
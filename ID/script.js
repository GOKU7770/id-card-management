document.getElementById('employeeForm').addEventListener('submit', function(event) {
    event.preventDefault(); // Prevent default form submission

    // Get form data
    const formData = {
        name: document.getElementById('name').value,
        number: document.getElementById('number').value,
        email: document.getElementById('email').value,
        id: document.getElementById('id').value,
        joiningDate: document.getElementById('joiningDate').value,
        workTime: document.getElementById('workTime').value,
        bloodGroup: document.getElementById('bloodGroup').value,
        address: document.getElementById('address').value,
        designation: document.getElementById('designation').value,
        photo: document.getElementById('photo').files[0] // File object
    };

    // Log the data in a structured format
    console.log("Form Data:", formData);

    // Handle Photo Upload (Example using FormData for multipart/form-data)
    const uploadFormData = new FormData();
    uploadFormData.append('name', formData.name);
    uploadFormData.append('number', formData.number);
    uploadFormData.append('email', formData.email);
    uploadFormData.append('id', formData.id);
    uploadFormData.append('joiningDate', formData.joiningDate);
    uploadFormData.append('workTime', formData.workTime);
    uploadFormData.append('bloodGroup', formData.bloodGroup);
    uploadFormData.append('address', formData.address);
    uploadFormData.append('designation', formData.designation);
    uploadFormData.append('photo', formData.photo); // Append the file

    // Example of sending the data to a server using fetch
    // (Replace '/upload' with your server endpoint)
    fetch('/upload', {
        method: 'POST',
        body: uploadFormData
    })
    .then(response => response.json())
    .then(data => {
        console.log('Server Response:', data);
        // Handle the server response, e.g., show a success message
    })
    .catch(error => {
        console.error('Error:', error);
        // Handle errors, e.g., show an error message
    });
});
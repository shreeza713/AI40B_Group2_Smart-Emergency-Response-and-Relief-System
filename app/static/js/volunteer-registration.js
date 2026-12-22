document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("use-current-location");
  const latitude = document.getElementById("latitude");
  const longitude = document.getElementById("longitude");
  const status = document.getElementById("location-status");
  if (!button || !latitude || !longitude || !status) return;

  const setStatus = (message, isError = false) => {
    status.textContent = message;
    status.classList.toggle("is-error", isError);
  };

  button.addEventListener("click", () => {
    if (!navigator.geolocation) {
      setStatus("Location sharing is not available in this browser.", true);
      return;
    }

    button.disabled = true;
    setStatus("Requesting your location...");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        latitude.value = position.coords.latitude.toString();
        longitude.value = position.coords.longitude.toString();
        button.disabled = false;
        setStatus("Coordinates added. Save the form to keep them.");
      },
      (error) => {
        button.disabled = false;
        if (error.code === error.PERMISSION_DENIED) {
          setStatus("Location access was denied. You can enter the coordinates manually.", true);
        } else if (error.code === error.POSITION_UNAVAILABLE) {
          setStatus("Your location could not be determined. Try again or enter it manually.", true);
        } else {
          setStatus("Location lookup timed out. Try again or enter it manually.", true);
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 },
    );
  });
});

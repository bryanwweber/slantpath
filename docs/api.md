# API reference

Both functions convert real inputs to float64 before checking limits and
computing attenuation. A value that rounds to an inclusive endpoint is
accepted. A frequency that rounds to zero is invalid in every mode.

::: slantpath.rain_attenuation

See [site rainfall and availability](examples.md#site-rainfall-and-availability).

::: slantpath.specific_attenuation

See the [worked examples](examples.md) for availability targets,
pairwise calculations, and inputs outside the model range.

## Runtime data

Prepare the P.839-4 freezing level archive in advance with
`slantpath.data.download()`. Set `SLANTPATH_OFFLINE=1` to check an existing
copy without network access. Rain attenuation still requires explicit rain
height and leaves the archive untouched.

::: slantpath.data.get_dir

::: slantpath.data.set_dir

::: slantpath.data.download

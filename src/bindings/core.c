#define PY_SSIZE_T_CLEAN
#define NPY_NO_DEPRECATED_API NPY_2_0_API_VERSION
#include <Python.h>
#include <numpy/arrayobject.h>
#include <numpy/ufuncobject.h>

extern void slantpath_p838(char *const *args, npy_intp count,
                           const npy_intp *strides);

static void attenuation_loop(char **args, const npy_intp *dimensions,
                             const npy_intp *strides, void *data)
{
    slantpath_p838(args, dimensions[0], strides);
}

static int core_exec(PyObject *module)
{
    // NumPy retains these tables for the lifetime of the ufunc.
    static PyUFuncGenericFunction loops[] = {attenuation_loop};
    static void *data[] = {NULL};
    static char types[] = {
        NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE
    };

    if (PyArray_ImportNumPyAPI() < 0 || PyUFunc_ImportUFuncAPI() < 0) {
        return -1;
    }
    PyObject *ufunc = PyUFunc_FromFuncAndData(
        loops, data, types, 1, 4, 1, PyUFunc_None, "specific_attenuation",
        "Specific rain attenuation (ITU-R P.838-3), in dB/km.", 0);
    if (ufunc == NULL) {
        return -1;
    }
    int result = PyModule_AddObjectRef(module, "specific_attenuation", ufunc);
    Py_DECREF(ufunc);
    return result;
}

static PyModuleDef_Slot slots[] = {
    {Py_mod_exec, core_exec},
    {0, NULL}
};

static struct PyModuleDef core = {
    PyModuleDef_HEAD_INIT,
    .m_name = "slantpath._core",
    .m_slots = slots,
};

PyMODINIT_FUNC PyInit__core(void)
{
    return PyModuleDef_Init(&core);
}

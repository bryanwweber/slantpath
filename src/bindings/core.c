#define PY_SSIZE_T_CLEAN
#define NPY_NO_DEPRECATED_API NPY_2_5_API_VERSION
#define NPY_TARGET_VERSION NPY_2_5_API_VERSION
#include <Python.h>
#include <numpy/arrayobject.h>
#include <numpy/ufuncobject.h>

extern void slantpath_p838(char *const *args, npy_intp count,
                           const npy_intp *strides);

extern void slantpath_p618(char *const *args, npy_intp count,
                           const npy_intp *strides);

static void specific_loop(char **args, const npy_intp *dimensions,
                          const npy_intp *strides, void *data)
{
    slantpath_p838(args, dimensions[0], strides);
}

static void rain_loop(char **args, const npy_intp *dimensions,
                      const npy_intp *strides, void *data)
{
    slantpath_p618(args, dimensions[0], strides);
}

static int add_ufunc(PyObject *module, const char *name, const char *doc,
                     PyUFuncGenericFunction *loops, int inputs)
{
    // Both loops have one signature with double inputs and one double output.
    // NumPy retains these tables for the lifetime of the ufunc.
    static void *data[] = {NULL};
    static char types[] = {
        NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE,
        NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE, NPY_DOUBLE
    };
    PyObject *ufunc = PyUFunc_FromFuncAndData(
        loops, data, types, 1, inputs, 1, PyUFunc_None, name, doc, 0);
    if (ufunc == NULL) {
        return -1;
    }
    int result = PyModule_AddObjectRef(module, name, ufunc);
    Py_DECREF(ufunc);
    return result;
}

static int core_exec(PyObject *module)
{
    static PyUFuncGenericFunction specific[] = {specific_loop};
    static PyUFuncGenericFunction rain[] = {rain_loop};
    if (PyArray_ImportNumPyAPI() < 0 || PyUFunc_ImportUFuncAPI() < 0) {
        return -1;
    }
    if (add_ufunc(module, "specific_attenuation",
                  "Specific rain attenuation (ITU-R P.838-3), in dB/km.",
                  specific, 4) < 0) {
        return -1;
    }
    return add_ufunc(module, "rain_attenuation",
                     "Annual rain attenuation (ITU-R P.618-14), in dB.",
                     rain, 8);
}

#ifdef Py_TARGET_ABI3T
PyABIInfo_VAR(abi_info);

PyMODEXPORT_FUNC PyModExport__core(void)
{
    static PySlot slots[] = {
        PySlot_STATIC_DATA(Py_mod_abi, &abi_info),
        PySlot_STATIC_DATA(Py_mod_name, "slantpath._core"),
        PySlot_FUNC(Py_mod_exec, core_exec),
        PySlot_DATA(Py_mod_gil, Py_MOD_GIL_NOT_USED),
        PySlot_DATA(Py_mod_multiple_interpreters, Py_MOD_MULTIPLE_INTERPRETERS_NOT_SUPPORTED),
        PySlot_END
    };
    return slots;
}
#else
static PyModuleDef_Slot slots[] = {
#ifdef Py_GIL_DISABLED
    {Py_mod_gil, Py_MOD_GIL_NOT_USED},
#endif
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
#endif

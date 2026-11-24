def ed(p, old, new):
    s = open(p).read()
    if new in s: print("already", p); return
    assert s.count(old) == 1, (p, s.count(old))
    open(p, "w").write(s.replace(old, new)); print("edited", p)
E = "build/soong/etc/prebuilt_etc.go"
ed(E, '	ctx.RegisterModuleType("prebuilt_renderscript_bitcode", PrebuiltRenderScriptBitcodeFactory)\n',
      '	ctx.RegisterModuleType("prebuilt_renderscript_bitcode", PrebuiltRenderScriptBitcodeFactory)\n'
      '	// local (athene 74)\n'
      '	ctx.RegisterModuleType("prebuilt_copyfiles_lib", PrebuiltCopyFilesLibFactory)\n'
      '	ctx.RegisterModuleType("prebuilt_copyfiles_lib64", PrebuiltCopyFilesLib64Factory)\n')
ed(E, '// prebuilt_renderscript_bitcode installs a *.bc file into /system/lib or /system/lib64.\n',
      '''// local (athene 74): PRODUCT_COPY_FILES blobs converted by fsgen. The renderscript factory is
// MultilibBoth and maps lib/ to lib64/ on the 64-bit variant, so lib/ and lib64/ copies of the
// same blob collided ("packaging conflict"). Install exactly where the copy rule put the file.
func PrebuiltCopyFilesLibFactory() android.Module {
	module := &PrebuiltEtc{}
	InitPrebuiltEtcModule(module, "lib")
	android.InitAndroidArchModule(module, android.DeviceSupported, android.MultilibCommon)
	android.InitDefaultableModule(module)
	return module
}

func PrebuiltCopyFilesLib64Factory() android.Module {
	module := &PrebuiltEtc{}
	InitPrebuiltEtcModule(module, "lib64")
	android.InitAndroidArchModule(module, android.DeviceSupported, android.MultilibCommon)
	android.InitDefaultableModule(module)
	return module
}

// prebuilt_renderscript_bitcode installs a *.bc file into /system/lib or /system/lib64.
''')
G = "build/soong/fsgen/prebuilt_etc_modules_gen.go"
ed(G, '''		"lib":                 etc.PrebuiltRenderScriptBitcodeFactory,
		"lib64":               etc.PrebuiltRenderScriptBitcodeFactory,''',
      '''		"lib":                 etc.PrebuiltCopyFilesLibFactory,   // local (athene 74)
		"lib64":               etc.PrebuiltCopyFilesLib64Factory, // local (athene 74)''')

#!/usr/bin/env python3
import sys
from setuptools import setup, Extension
try:
    from setuptools.command.build import build
except ImportError:
    # setuptools older than 62.4, the last series that supports Python 3.6
    from distutils.command.build import build
from setuptools.command.install import install

# Although setuptools supports swig, it fails to copy the generated
# Python wrapper: http://stackoverflow.com/questions/12491328

class Install(install):
    def run(self):
        self.run_command('build_ext')
        install.run(self)

class Build(build):
    def run(self):
        self.run_command('build_ext')
        build.run(self)

cmdclass = { 'install': Install, 'build': Build }

name = 'libnfs'
# The wheels bundle libnfs master (LIBNFS_REF in
# .github/scripts/build-libnfs.sh), so this is a post-release of the last
# libnfs tag, 8.1.0.
version = '8.1.0.post4'
readme = 'README.md'
with open(readme, "r") as f:
    long_description = f.read()

if sys.platform == 'win32':
    # MSVC: no -g; upstream names the Windows library libnfs.lib, and the
    # static libnfs needs the Windows system libraries.
    _args = []
    _libs = ['libnfs', 'ws2_32', 'iphlpapi', 'advapi32']
else:
    _args = ['-g']
    _libs = ['nfs']

_libnfs = Extension(name='libnfs._libnfs',
                   sources=['libnfs/libnfs.i'],
                   swig_opts=['-shadow', '-threads'],
                   extra_link_args=_args,
                   extra_compile_args=_args,
                   libraries=_libs,
)


setup(name = name,
      version = version,
      description = 'NFS client for Python.',
      long_description = long_description,
      long_description_content_type = 'text/markdown',
      license = 'LGPLv2.1',
      platforms = ['any'],
      author = 'Ronnie Sahlberg',
      author_email = 'ronniesahlberg@gmail.com',
      maintainer = 'Rida Shamasneh',
      maintainer_email = 'ridahani@gmail.com',
      url = 'https://github.com/RidaShamasneh/libnfs-python/',
      packages = ['libnfs'],
      python_requires='>=3.6',
      classifiers = [
          'Development Status :: 4 - Beta',
          'Intended Audience :: Developers',
          'Operating System :: OS Independent',
          'Programming Language :: C',
          'Programming Language :: Python',
          'Programming Language :: Python :: 3 :: Only',
          'Topic :: Software Development :: Libraries :: Python Modules',
          'Topic :: Communications :: File Sharing',
          'Topic :: System :: Filesystems',
      ],
      ext_modules = [_libnfs],
      cmdclass = cmdclass,
      )

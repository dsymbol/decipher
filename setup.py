from setuptools import setup, find_packages

setup(
    name='decipher',
    url='https://github.com/dsymbol/decipher',
    author='dsymbol',
    install_requires=[
        'transformers',
        'optimum',
        'accelerate',
        'tqdm',
        'gradio',
        'ffutils',
        'stable-ts==2.17.3',
    ],
    extras_require={
        'pegasus': ['twelvelabs>=1.2.8'],
    },
    packages=find_packages(),
    entry_points={
        'console_scripts': [
            'decipher = decipher.__main__:main'
        ]
    }
)

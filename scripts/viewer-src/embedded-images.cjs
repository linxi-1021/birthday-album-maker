const fs = require('node:fs');

const replacement = String.raw`
	loadImageSource( sourceIndex, loader ) {

		const parser = this;
		const json = this.json;
		const options = this.options;

		if ( this.sourceCache[ sourceIndex ] !== undefined ) {

			return this.sourceCache[ sourceIndex ].then( ( texture ) => texture.clone() );

		}

		const sourceDef = json.images[ sourceIndex ];
		const sourceURI = sourceDef.bufferView !== undefined
			? 'bufferView:' + sourceDef.bufferView
			: sourceDef.uri || '';

		let texturePromise;

		if ( sourceDef.bufferView !== undefined ) {

			texturePromise = parser.getDependency( 'bufferView', sourceDef.bufferView ).then( function ( bufferView ) {

				const blob = new Blob( [ bufferView ], { type: sourceDef.mimeType } );
				const manager = options.manager || loader.manager;
				const managerURL = 'bufferView:' + sourceDef.bufferView;
				manager.itemStart( managerURL );

				const decodeWithImageElement = function () {

					return new Promise( function ( resolve, reject ) {

						const reader = new FileReader();

						reader.onload = function () {

							const image = new Image();
							image.onload = function () {

								const texture = new Texture( image );
								texture.needsUpdate = true;
								resolve( texture );

							};
							image.onerror = function () {

								reject( new Error( 'THREE.GLTFLoader: Failed to decode embedded image ' + sourceIndex ) );

							};
							image.src = reader.result;

						};
						reader.onerror = function () {

							reject( reader.error || new Error( 'THREE.GLTFLoader: Failed to read embedded image ' + sourceIndex ) );

						};
						reader.readAsDataURL( blob );

					} );

				};

				let decodePromise;

				if ( loader.isImageBitmapLoader === true && typeof createImageBitmap === 'function' ) {

					decodePromise = Promise.resolve().then( function () {

						return createImageBitmap( blob, Object.assign( {}, loader.options, { colorSpaceConversion: 'none' } ) );

					} ).then( function ( imageBitmap ) {

						const texture = new Texture( imageBitmap );
						texture.needsUpdate = true;

						return texture;

					} ).catch( decodeWithImageElement );

				} else {

					decodePromise = decodeWithImageElement();

				}

				return decodePromise.then( function ( texture ) {

					manager.itemEnd( managerURL );

					return texture;

				}, function ( error ) {

					manager.itemError( managerURL );
					manager.itemEnd( managerURL );

					throw error;

				} );

			} );

		} else if ( sourceDef.uri !== undefined ) {

			texturePromise = new Promise( function ( resolve, reject ) {

				loader.load( LoaderUtils.resolveURL( sourceURI, options.path ), function ( image ) {

					if ( loader.isImageBitmapLoader === true ) {

						const texture = new Texture( image );
						texture.needsUpdate = true;
						resolve( texture );

					} else {

						resolve( image );

					}

				}, undefined, reject );

			} );

		} else {

			throw new Error( 'THREE.GLTFLoader: Image ' + sourceIndex + ' is missing URI and bufferView' );

		}

		const promise = texturePromise.then( function ( texture ) {

			assignExtrasToUserData( texture, sourceDef );
			texture.userData.mimeType = sourceDef.mimeType || getImageURIMimeType( sourceDef.uri );

			return texture;

		} ).catch( function ( error ) {

			console.error( 'THREE.GLTFLoader: Couldn\'t load texture', sourceURI );
			throw error;

		} );

		this.sourceCache[ sourceIndex ] = promise;

		return promise;

	}
`;

function patchGLTFLoader(contents, filename = 'GLTFLoader.js') {
  const startMarker = '\tloadImageSource( sourceIndex, loader ) {';
  const endMarker = '\n\t/**\n\t * Asynchronously assigns a texture to the given material parameters.';
  const start = contents.indexOf(startMarker);
  const end = contents.indexOf(endMarker, start);

  if (start < 0 || end < 0 || contents.indexOf(startMarker, start + startMarker.length) >= 0) {
    throw new Error(`Unsupported Three.js GLTFLoader source; refusing to build an unpatched viewer: ${filename}`);
  }

  return contents.slice(0, start) + replacement + contents.slice(end);
}

module.exports = {
  name: 'direct-decode-embedded-gltf-images',
  setup(build) {
    build.onLoad({ filter: /[\\/]GLTFLoader\.js$/ }, async args => ({
      contents: patchGLTFLoader(await fs.promises.readFile(args.path, 'utf8'), args.path),
      loader: 'js',
    }));
  },
};

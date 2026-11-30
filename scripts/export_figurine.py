"""Run in Blender on a finished .blend: export a display GLB and an editable-mesh audit.
Blender -b file.blend --python-exit-code 1 -P this_file -- --project R --output model/v1
"""
import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy


def main(args):
    root = args.project.resolve(); source = Path(bpy.data.filepath).resolve()
    dest = (root / args.output).resolve()
    if not root.is_dir() or not bpy.data.filepath or not source.is_relative_to(root):
        raise ValueError('Open a saved working .blend inside the selected project')
    if not dest.is_relative_to(root) or dest == root or dest.exists():
        raise ValueError('Choose an unused output directory inside the project')
    layer = bpy.context.view_layer
    if args.collection:
        coll = bpy.data.collections.get(args.collection)
        if not coll: raise ValueError('Unknown collection: '+args.collection)
        allowed = set(coll.all_objects)
    else:
        allowed = set(layer.objects)
    bpy.ops.object.select_all(action='DESELECT')
    objects = [o for o in layer.objects if o in allowed and o.visible_get() and o.type in {'MESH','EMPTY'}]
    meshes = [o for o in objects if o.type == 'MESH']
    if not meshes: raise ValueError('No visible character meshes')
    for obj in objects: obj.select_set(True)
    graph = bpy.context.evaluated_depsgraph_get(); rows = []
    for obj in meshes:
        evaluated = obj.evaluated_get(graph); mesh = evaluated.to_mesh(); bm = bmesh.new()
        try:
            bm.from_mesh(mesh); mesh.calc_loop_triangles()
            rows.append({'object':obj.name,'vertices':len(bm.verts),'triangles':len(mesh.loop_triangles),
                         'boundary_edges':sum(e.is_boundary for e in bm.edges),
                         'nonmanifold_edges_including_boundary':sum(not e.is_manifold for e in bm.edges)})
        finally:
            bm.free(); evaluated.to_mesh_clear()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage=Path(tmp)/'export';stage.mkdir();glb=stage/'character.glb'
        result=bpy.ops.export_scene.gltf(filepath=str(glb),export_format='GLB',use_selection=True,
            export_animations=False,export_skins=False,export_apply=True,export_materials='EXPORT',export_yup=True,
            export_image_format='AUTO',export_draco_mesh_compression_enable=False)
        if 'FINISHED' not in result or not glb.is_file(): raise RuntimeError('Blender export failed')
        with glb.open('rb') as f:
            sha=hashlib.sha256()
            while block:=f.read(1024*1024): sha.update(block)
        report={'source':source.relative_to(root).as_posix(),'blender':bpy.app.version_string,'purpose':'static web display, not print certification',
                'collection':args.collection,'evaluated_meshes':rows,'glb':'character.glb','bytes':glb.stat().st_size,'sha256':sha.hexdigest()}
        (stage/'mesh-check.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8'); stage.rename(dest)
    print('Exported:',dest)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True)
    p.add_argument('--output',required=True);p.add_argument('--collection',help='Optional character collection; defaults to visible meshes')
    main(p.parse_args(sys.argv[sys.argv.index('--')+1:]))

"""Check a declared Python version against one selected direct dependency wheel."""
import argparse
from email.parser import BytesParser
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version


def metadata(path):
    with ZipFile(path) as archive:
        matches = [item for item in archive.infolist() if item.filename.endswith('.dist-info/METADATA')]
        if len(matches) != 1 or matches[0].file_size > 1024 * 1024:
            raise ValueError('Expected exactly one bounded wheel METADATA entry')
        result = BytesParser().parsebytes(archive.read(matches[0]))
    for field in ('Name', 'Version', 'Requires-Python'):
        values = result.get_all(field, [])
        if len(values) != 1 or not values[0].strip():
            raise ValueError('Missing or nonunique required metadata field: ' + field)
    return result


def compare(project, dependency, target):
    target = Version(target)
    p = metadata(project)
    d = metadata(dependency)
    requirements = map(Requirement, p.get_all('Requires-Dist', []))
    matches = [r for r in requirements if canonicalize_name(r.name) == canonicalize_name(d['Name'])]
    if len(matches) != 1:
        raise ValueError('Expected one selected direct dependency requirement')
    req = matches[0]
    if req.marker or req.url or req.extras:
        raise ValueError('Conditional, URL and extra requirements are unsupported')
    if not req.specifier.contains(Version(d['Version']), prereleases=True):
        raise ValueError('Selected dependency version does not satisfy project requirement')
    root_support = SpecifierSet(p['Requires-Python']).contains(target, prereleases=True)
    dep_support = SpecifierSet(d['Requires-Python']).contains(target, prereleases=True)
    status = ('root_rejects_target' if not root_support else
              'selected_dependency_rejects_target' if not dep_support else 'metadata_compatible')
    return {'project': p['Name'], 'project_version': p['Version'], 'project_python': p['Requires-Python'],
            'requirement': str(req), 'dependency': d['Name'], 'dependency_version': d['Version'],
            'dependency_python': d['Requires-Python'], 'target': str(target), 'status': status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('dependency', type=Path)
    parser.add_argument('--python', required=True, dest='target')
    args = parser.parse_args()
    try:
        result = compare(args.project, args.dependency, args.target)
    except (ValueError, OSError, BadZipFile) as exc:
        parser.exit(2, f'Cannot check selected wheel metadata: {exc}\n')
    print(json.dumps(result, indent=2))
    return int(result['status'] == 'selected_dependency_rejects_target')


if __name__ == '__main__':
    raise SystemExit(main())

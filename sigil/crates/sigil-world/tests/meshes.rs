//! Meshes given point by point.
//!
//! What is drawn of one needs a graphics device. Setting `SIGIL_NO_GPU` skips
//! that on a machine that has none; without it a missing device fails.

mod common;

use common::{Opened, SIZE, flat, object};
use sigil_core::Color;
use sigil_world::{Body, KeptScene, Light, Material, Mesh, Ray, Thing};

/// A sheet with a wave in it, its points in rows, and the triangles over them.
fn wave() -> (Vec<[f64; 3]>, Vec<[f32; 2]>, Vec<u32>) {
    let side = 12;
    let place = |at: u32| f64::from(at) / f64::from(side);
    let (mut points, mut uvs, mut indices) = (Vec::new(), Vec::new(), Vec::new());
    for row in 0..=side {
        for column in 0..=side {
            let (x, y) = (place(column) * 1.6 - 0.8, 0.8 - place(row) * 1.6);
            points.push([x, y, 0.2 * (4.0 * x + y * y).sin()]);
            uvs.push([place(column) as f32, place(row) as f32]);
            if row < side && column < side {
                let (corner, below) = (row * (side + 1) + column, (row + 1) * (side + 1) + column);
                indices.extend([corner, below, corner + 1, corner + 1, below, below + 1]);
            }
        }
    }
    (points, uvs, indices)
}

/// The mean of the triangles round each point, the larger ones counting for more.
fn mean_of_triangles(points: &[[f64; 3]], indices: &[u32]) -> Vec<[f32; 3]> {
    let mut sums = vec![[0.0f64; 3]; points.len()];
    for triangle in indices.chunks(3) {
        let [a, b, c] = [0, 1, 2].map(|at| points[triangle[at] as usize]);
        let side = |to: [f64; 3]| [to[0] - a[0], to[1] - a[1], to[2] - a[2]];
        let (u, v) = (side(b), side(c));
        let across = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
        for index in triangle {
            for (sum, part) in sums[*index as usize].iter_mut().zip(across) {
                *sum += part;
            }
        }
    }
    sums.into_iter()
        .map(|sum| {
            let length = sum.iter().map(|part| part * part).sum::<f64>().sqrt();
            sum.map(|part| (part / length) as f32)
        })
        .collect()
}

#[test]
fn a_mesh_given_without_normals_is_drawn_and_met_as_one_told_the_mean_of_its_triangles() {
    let (points, uvs, indices) = wave();
    let told = Some(mean_of_triangles(&points, &indices));
    let told = Mesh::triangles(points.clone(), told, uvs.clone(), indices.clone()).unwrap();
    let left_out = Mesh::triangles(points, None, uvs, indices).unwrap();

    let met = |mesh: &Mesh| {
        let mut scene = KeptScene::new();
        let material = scene.add_materials(vec![Material::default()]).unwrap()[0];
        let _ = scene.mount(None, vec![Thing::Body(Body { mesh: mesh.clone(), material, instances: None })]).unwrap();
        let along = |at: u32| Ray { origin: [-0.71 + 0.13 * at as f32, 0.31, 3.0], direction: [0.0, 0.0, -1.0] };
        (0..12).map(|at| scene.raycast(&along(at)).unwrap()[0].normal).collect::<Vec<_>>()
    };
    for (left_out, told) in met(&left_out).into_iter().zip(met(&told)) {
        assert!(left_out.iter().zip(told).all(|(a, b)| (a - b).abs() < 1.0e-6), "{left_out:?} for {told:?}");
    }

    let Some(opened) = Opened::new() else { return };
    let mut world = opened.world(SIZE, SIZE).unwrap();
    let mut frame = |mesh: &Mesh| {
        let mut scene = flat();
        scene.lights = vec![Light::Directional {
            illuminance: 4000.0,
            color: Color::WHITE,
            direction: [-2.0, -1.0, -1.0],
            angular_size: 0.0,
            shadows: None,
        }];
        scene.objects.push(object("wave", mesh.clone(), Material { roughness: 0.4, ..Material::default() }));
        world.render(&scene).unwrap()
    };
    let (left_out, told) = (frame(&left_out), frame(&told));
    assert!(left_out == told);
    let shades: std::collections::HashSet<_> = left_out.chunks(4).map(|pixel| pixel[0]).collect();
    assert!(shades.len() > 20, "the wave is shaded in {} ways", shades.len());
}

#[test]
fn a_mesh_faces_the_same_way_wherever_its_points_are_in_whatever_unit_and_beside_whatever_else() {
    let (points, uvs, indices) = wave();
    let normals = |points: Vec<[f64; 3]>| {
        let mesh = Mesh::triangles(points, None, uvs.clone(), indices.clone()).unwrap();
        let Mesh::Triangles { normals, .. } = mesh else { panic!("triangles are triangles") };
        normals.to_vec()
    };
    let here = mean_of_triangles(&points, &indices);
    for (scale, off) in [(1.0, 0.0), (1.0, 1.0e3), (1.0, 1.0e5), (1.0, 1.0e6), (1.0e-12, 0.0), (1.0e12, 0.0)] {
        let there = normals(points.iter().map(|point| point.map(|part| part * scale + off)).collect());
        for (there, here) in there.into_iter().zip(&here) {
            let apart = there.iter().zip(here).map(|(a, b)| (a - b).abs()).fold(0.0, f32::max);
            assert!(apart < 1.0e-6, "{there:?} for {here:?}, {scale} times as large and {off} off");
        }
    }
    // One point far away is in a triangle of its own row alone.
    let mut stretched = points.clone();
    *stretched.last_mut().unwrap() = [1.0e6, -1.0e6, 0.0];
    let row = 13;
    let apart = |(one, other): (&[f32; 3], &[f32; 3])| one.iter().zip(other).all(|(a, b)| (a - b).abs() < 1.0e-6);
    assert!(normals(stretched).iter().zip(&here).take(points.len() - 2 * row).all(apart));
}

#[test]
fn a_point_that_no_triangle_says_anything_of_faces_the_viewer() {
    // The last point is in no triangle, and the first three are in one that
    // faces each way.
    let points = vec![[0.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], [5.0, 5.0, 5.0]];
    let mesh = Mesh::triangles(points, None, vec![[0.0; 2]; 4], vec![0, 1, 2, 2, 1, 0]).unwrap();
    let Mesh::Triangles { normals, .. } = mesh else { panic!("triangles are triangles") };
    assert_eq!(normals.to_vec(), [[0.0, 0.0, 1.0]; 4]);
    assert!(Mesh::triangles(Vec::new(), None, Vec::new(), Vec::new()).is_ok());
}

#[test]
fn lists_that_are_no_whole_triangles_are_refused_with_what_is_wrong() {
    let three = || (vec![[0.0; 3]; 3], vec![[0.0; 2]; 3]);
    let (points, uvs) = three();
    let refused = Mesh::triangles(points, None, uvs, vec![0, 1, 3]).unwrap_err().to_string();
    assert!(refused.contains("not whole triangles over its 3 points"), "{refused}");
    let (points, uvs) = three();
    let refused = Mesh::triangles(points, Some(vec![[0.0, 0.0, 1.0]; 2]), uvs, vec![0, 1, 2]).unwrap_err().to_string();
    assert!(refused.contains("3 positions, 2 normals"), "{refused}");
}

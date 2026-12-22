
// Native boundary expansion. Enumerate every one-byte substitution,
// including invalid encodings, on canonical seeds with zero/one length fields.
#[test]
fn p27_roundtrip() {
    let mut accepted = 0;
    let mut differences = 0;
    let mut shortest = Vec::new();
    for tag in 0..=u8::MAX {
        let Ok(class) = Class::from_tag(tag) else { continue };
        for id in [vec![],vec![0]] {
            for op in [Op::Put(vec![]),Op::Put(vec![0]),Op::Delete] {
                let mut seed = Vec::new();
                encode_row(&Row { class, id:id.clone(), ts:0, op }, &mut seed).unwrap();
                let mut rest = seed.as_slice();
                let original = decode_row(&mut rest).unwrap();
                let mut check = Vec::new();
                encode_row(&original, &mut check).unwrap();
                assert!(rest.is_empty() && seed == check);
                for i in 0..seed.len() {
                    let mut input = seed.clone();
                    for byte in 0..=u8::MAX {
                        if byte == seed[i] { continue; }
                        input[i] = byte;
                        let mut cursor = input.as_slice();
                        if let Ok(row) = decode_row(&mut cursor) {
                            accepted += 1;
                            let consumed = input.len()-cursor.len();
                            let mut out = Vec::new();
                            encode_row(&row,&mut out).unwrap();
                            if input[..consumed] != out {
                                differences += 1;
                                if shortest.is_empty() || input.len() < shortest.len() {
                                    shortest = input.clone();
                                    println!("P27 mismatch {:?} consumed {} output {:?}",input,consumed,out);
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    println!("P27 counts {accepted} {differences}");
    assert!(accepted > 0);
    assert_eq!(differences,0,"accepted prefixes must round-trip");
}

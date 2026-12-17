//! Query the existing stock rustc_public ABI, without internal conversion or debug parsing.
#![feature(rustc_private)]
extern crate rustc_driver;
// Required by the upstream run! bootstrap macro; no direct queries in this consumer.
extern crate rustc_middle;
extern crate rustc_interface;
extern crate rustc_public;
use rustc_public::{CrateDef, ItemKind};
use rustc_public::abi::{ArgAttributes, ArgExtension, PassMode};
use std::ops::ControlFlow;

fn emit(name: &str, part: &str, attrs: &ArgAttributes) {
    let r=attrs.regular();
    let ext=match attrs.arg_extension() {ArgExtension::None=>"none",ArgExtension::Zext=>"zext",ArgExtension::Sext=>"sext"};
    let align=attrs.pointee_align().map_or_else(||"none".to_string(),|a|a.to_string());
    println!("ABI\t{name}\t{part}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
        u8::from(r.no_alias),u8::from(r.non_null),u8::from(r.read_only),u8::from(r.no_free),
        u8::from(r.no_undef),u8::from(r.in_reg),u8::from(r.writable),u8::from(r.captures_none),
        u8::from(r.captures_address),u8::from(r.captures_read_only),attrs.pointee_size().bytes(),align,ext);
}
fn analyze()->ControlFlow<()> {
    let items=rustc_public::all_local_items();
    let item=items.iter().find(|i|i.kind()==ItemKind::Fn && i.name()=="abi_fixture::abi_probe").expect("probe");
    let abi=item.ty().kind().fn_sig().expect("signature").fn_ptr_abi().expect("signature ABI");
    let names=["shared","cell","raw_const","unique","pinned","raw_mut","nullable","slice","slice_mut","zst","indirect"];
    assert_eq!(abi.args.len(),names.len());
    for (name,arg) in names.iter().zip(&abi.args) {
        match &arg.mode {
            PassMode::Direct(a)=>emit(name,"direct",a),
            PassMode::Pair(data,meta)=>{emit(name,"data",data);emit(name,"metadata",meta);},
            PassMode::Indirect{attrs,..}=>emit(name,"indirect",attrs),
            _=>panic!("unexpected pass mode for {name}"),
        }
    }
    let PassMode::Direct(ret)=&abi.ret.mode else {panic!("return ABI")};
    emit("return","direct",ret);
    println!("COMPLETE\t{}",names.len());
    ControlFlow::Continue(())
}
fn main(){
    let mut args:Vec<String>=std::env::args().collect();
    args.remove(0);
    rustc_public::run!(&args,analyze).expect("ABI callback");
}

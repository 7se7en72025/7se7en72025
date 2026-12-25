@compilers = external constant i8
@clangir = external global i8

define void @raiyyan() {
entry:
  %a = call i32 @love(ptr @compilers)
  %b = call i32 @love(ptr @compilers)
  %c = call i32 @love(ptr @compilers)
  %nap = call i32 @sleep(i32 8)
  call void @touch_grass()
  br i1 false, label %gym, label %work

gym:
  call void @leg_day()
  br label %work

work:
  call void @ship(ptr @clangir, i32 %a, i32 %b, i32 %c)
  ret void
}

declare i32 @love(ptr) #0
declare i32 @sleep(i32) #0
declare void @touch_grass() #0
declare void @leg_day()
declare void @ship(ptr, i32, i32, i32)

attributes #0 = { nounwind willreturn memory(none) }

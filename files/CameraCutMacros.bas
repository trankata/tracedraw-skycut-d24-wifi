Attribute VB_Name = "CameraCutMacros"
Option Explicit

Public Sub ShowCameraCut()
    frmCameraCut.Show 0
End Sub

Public Sub AddCameraCutMarks(dist As Double, arm As Double, thick As Double, tri As Double)
    ActiveDocument.Unit = cdrMillimeter
    ActiveDocument.ReferencePoint = cdrBottomLeft
    Dim markLayer As Object, cutLayer As Object, printLayer As Object
    Dim sh As Object, cv As Object, sp As Object, mk As Object
    Dim x0 As Double, y0 As Double, x1 As Double, y1 As Double
    Dim has As Boolean

    Set markLayer = EL("Mark")
    Set cutLayer = EL("Cut")
    Set printLayer = EL("Print")
    OL markLayer, cutLayer, printLayer
    If markLayer.Shapes.Count > 0 Then MsgBox "Remove marks first.": Exit Sub
    CL markLayer

    has = False
    For Each sh In cutLayer.Shapes
        If sh.PositionX < x0 Or Not has Then x0 = sh.PositionX
        If sh.PositionY < y0 Or Not has Then y0 = sh.PositionY
        If sh.PositionX + sh.SizeWidth > x1 Or Not has Then x1 = sh.PositionX + sh.SizeWidth
        If sh.PositionY + sh.SizeHeight > y1 Or Not has Then y1 = sh.PositionY + sh.SizeHeight
        has = True
    Next sh
    If Not has Then
        MsgBox "No objects in Cut."
        Exit Sub
    End If

    Dim left As Double, right As Double, bottom As Double, top As Double
    left = x0 - dist: right = x1 + dist
    bottom = y0 - dist: top = y1 + dist

    AL markLayer, left, top, 1, -1, arm, thick, "LMark TL"
    AL markLayer, right, top, -1, -1, arm, thick, "LMark TR"
    AL markLayer, left, bottom, 1, 1, arm, thick, "LMark BL"
    AL markLayer, right, bottom, -1, 1, arm, thick, "LMark BR"

    Set cv = Application.CreateCurve
    Set sp = cv.CreateSubPath((left + right) / 2 - tri / 2, bottom - tri)
    sp.AppendLineSegment (left + right) / 2 + tri / 2, bottom - tri
    sp.AppendLineSegment (left + right) / 2, bottom
    sp.Closed = True
    Set mk = markLayer.CreateCurve(cv)
    mk.Name = "TMark"
    mk.Fill.ApplyUniformFill Application.CreateRGBColor(0, 0, 0)
    mk.Outline.Width = 0

    markLayer.Visible = True
    markLayer.Printable = True
    cutLayer.Printable = False
    printLayer.Printable = True
End Sub

Public Sub RemoveCameraCutMarks()
    Dim markLayer As Object, cutLayer As Object
    Set markLayer = FL("Mark")
    If Not markLayer Is Nothing Then CL markLayer
    Set cutLayer = FL("Cut")
    If Not cutLayer Is Nothing Then cutLayer.Printable = True
End Sub

Private Sub AL(layer As Object, x As Double, y As Double, sx As Integer, sy As Integer, arm As Double, thick As Double, nm As String)
    Dim cv As Object, sp As Object, sh As Object
    Set cv = Application.CreateCurve
    Set sp = cv.CreateSubPath(x + sx * arm, y)
    sp.AppendLineSegment x, y
    sp.AppendLineSegment x, y + sy * arm
    Set sh = layer.CreateCurve(cv)
    sh.Name = nm
    sh.Fill.ApplyNoFill
    sh.Outline.Width = thick
    sh.Outline.Color = Application.CreateRGBColor(0, 0, 0)
End Sub

Sub OL(m, c, p)
    Dim t
    Set t = ActivePage.AllLayers.Top
    If Not (m Is t) Then m.MoveAbove t
    c.MoveBelow m
    p.MoveBelow c
End Sub

Private Function FL(nm As String) As Object
    Dim l As Object
    For Each l In ActivePage.Layers
        If l.Name = nm Then
            Set FL = l
            Exit Function
        End If
    Next l
    Set FL = Nothing
End Function

Private Function EL(nm As String) As Object
    Dim l As Object
    Set l = FL(nm)
    If l Is Nothing Then Set l = ActivePage.CreateLayer(nm)
    l.Visible = True
    Set EL = l
End Function

Private Sub CL(layer As Object)
    Dim i As Long
    For i = layer.Shapes.Count To 1 Step -1
        layer.Shapes.Item(i).Delete
    Next i
End Sub
